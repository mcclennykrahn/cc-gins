# cc-gins 进度与做法说明（STATUS）

> 快照日期：2026-12-02（UTC-8）  
> 仓库：https://github.com/mcclennykrahn/cc-gins  
> 基准提交：`403e788`（`Audit pre-gap wheel calibration versus continued speed aiding`；其父提交为 `7246680`）  
> **本仓库尚未达到 V0.8：`confirmed_v08=false`，强制 DETECTION 为 FAIL。不得把当前代码称作 V0.8。**  
> 包装版本仍为 `pyproject.toml` 中的 **0.1.0**。本文指标只来自仓库代码、已有文档、测试实际结果和内部交付记录，不编造。

## English summary

cc-gins (Consistency-Calibrated GNSS/INS) is a testable loosely coupled GNSS/INS prototype: inertial mechanization (ESKF / right-invariant InEKF), optional learned vehicle-motion pseudo-measurements, ACI variance calibration, ZUPT / wheel-speed constraints, and spoofing monitors (DR-CUSUM / NIS-CUSUM). It is **not** a confirmed V0.8. The scheme audit is mid-stream (`MID_AUDIT`). DETECTION remains FAIL. Full-scheme acceptance still lacks complete evidence (forward-speed observability, joint source covariance/calibration/HPL, independent field transfer, and DETECTION).

On the current native seed-900 simulation used by the latest startup-velocity audit (`7246680`, after arm): horizontal RMSE is **0.866504 m** (GNSS-available), **1.612060 m** (30 s outage window 60–90 s), and **11.057185 m** (60 s outage window 120–180 s). Overall horizontal RMSE is **7.049255 m**, maximum **27.843559 m**. The long outage accounts for **98.3498%** of horizontal SSE. Accuracy was **not** promoted after the startup velocity/attitude covariance transport fix.

## 1. 项目定位

**cc-gins**（Consistency-Calibrated GNSS/INS）是一个可运行、可测试的松组合导航原型。要解决的问题是：

- GNSS 中断时，用学习得到的车辆运动伪观测约束惯导漂移，并评估学习观测方差与滤波协方差的经验一致性；
- 在 GNSS 被慢漂移欺骗时，检测并剔除。

数值结果分三类数据源，均须由仓库脚本实际跑出，不能口头外推：

1. 仿真（`ccgins/sim.py`）；
2. KITTI raw（真实 OXTS IMU 与真值，GNSS 为合成，并在 IMU 上注入 MEMS 级误差）；
3. i2Nav awesome-gins（真实 MEMS IMU×4 + 真实 RTK + 真值）。

方案与文献在 `docs/`（如 `literature_review.md`、`project_proposal.md`、`proposal_alignment_matrix.md`）。方案文档是设计证据，**不代表实现已经完成或已经达到某一版本门槛**。ACI 不构成数学上的闭环完好性保证。

## 2. 架构与模块

核心库在 `ccgins/`，配置在 `configs/`，实验脚本在 `scripts/`，指标与图在 `results/`。

| 模块 | 文件 | 作用 |
|---|---|---|
| 几何 | `geometry.py` | SO(3) Exp/Log、左雅可比、欧拉角 |
| 仿真 | `sim.py` | 车辆轨迹（停车、转弯、侧偏）；MEMS IMU 误差；1 Hz GNSS（有色多路径、杆臂、中断、斜坡欺骗） |
| 滤波 | `filters.py` | 惯导机械编排（ENU / FLU）；15 维 ESKF（Joseph 更新）；右不变 InEKF（SE₂(3) + 可加性零偏） |
| 启动对准 | `startup.py` | 传感器启动对准与拒绝逻辑；速度/姿态及其协方差的传递（当前审计焦点） |
| 流式接口 | `stream.py` | `StreamingNavigator`：`push_imu` / `push_gnss` / `push_odometry`，支持乱序 GNSS 按时间戳插入 |
| 轮速 / 停车 | `wheel.py`、`zupt.py` | 轮速约束、滑移/节奏/停驶确认；因果 ZUPT（默认关闭，需标定） |
| 学习伪观测 | `learning.py` | legacy MotionNet 与 MotionNet TCN；机体系速度均值/方差；相关性膨胀 |
| 一致性校准 | `aci.py` | 自适应共形推断，GNSS 健康时估计 κ，中断时冻结并按时长膨胀 |
| 完好性 | `integrity.py` | 双通道 DR-CUSUM 欺骗检测；另有单通道 NIS-CUSUM 基线 |
| 自适应 R | `adaptive.py` | 可选 Sage-Husa（默认关） |
| 评估 / CLI | `metrics.py`、`cli.py`、`pipeline.py` | 水平/3D RMSE、覆盖率、ANEES；`ccgins run --config ...` |

主研究路径（M0–M6）是批量 InEKF 松组合 + 学习车体速度/hybrid + ACI/中断膨胀 + Huber GNSS + 双通道 DR-CUSUM。TCN 不是默认工作方法。ZUPT、轮速、自适应 R、基线距离耦合等是可开关的能力，不替代主线验证。

## 3. 核心算法与方法（摘要）

细节和历史实验数字以 [README.md](../README.md) 各节为准，那些表格都要求由脚本复现，这里只概括方法。

- **组合滤波**：ESKF 与右不变 InEKF 松组合 GNSS（带杆臂），可选 Huber 白化新息与协方差膨胀。
- **启动对准与协方差**：用传感器启动段估计姿态/速度，并把速度-姿态交叉协方差按几何正确传递到滤波初值（`7246680` 修的就是这一块的遗漏）。对准拒绝必须是因果的，不能用未来数据。
- **运动约束**：NHC（侧向/垂向速度为零）；可选学习前向速度；hybrid 把二者组合。网络误差有时间相关，用 \(n_\mathrm{eff}=1+2\sum\rho_k\) 放大伪观测方差。ACI 在 GNSS 健康时校准 κ。v3 增加前向残差偏差监测，一旦触发就锁存回退到 NHC，避免「方差看起来正常但均值有偏」的发散。
- **轮速 / 停驶**：流式与批量都可接入轮速；无效样本会撤销停驶确认；静止更新要求完整安静的陀螺窗口，并尊重地球自转设置。这些约束用于压中断漂移，但实测轮速精度结论仍不足。
- **欺骗检测**：独立航位推算通道 B 周期性由主滤波器重置，对 GNSS 与 B 的差做 CUSUM。真实 RTK 上单通道 NIS-CUSUM 往往更快，不能把仿真结论直接说成实车结论。

## 4. 当前完成度

### 4.1 功能状态

已实现且可在仓库中运行的能力见 README「已实现内容」表（仿真器、ESKF/InEKF、流式接口、ZUPT/轮速、学习伪观测、ACI、DR-CUSUM、KITTI/i2Nav 流程、CLI 等）。近期方案审计还处理了启动对准、轮速停驶、有色 GNSS、地球自转与静止更新等具体几何/因果问题。

**没有被接受为 V0.8。** 当前 `origin/main` 上最新提交 `403e788` 是一轮新增轮速时间表消融（中断前标定 vs 持续轮速辅助）：`production_changed=false`，三个种子上「只在中断前标定」的长中断水平误差都变差，持续显式轮速则都改进，**没有对默认导航做精度晋升**。种子 900 的原生误差预算与父提交 `7246680` 一致。

再往前，启动速度/姿态协方差审计（候选 `startup_velocity_1796278612481853536`，提交 `7246680`）的内部结论是：

- 状态：`MID_AUDIT`（方案级验收证据不完整）
- `confirmed_v08=false`
- `detection=FAIL`
- `accuracy_promoted=false`（该修复没有带来精度晋升）
- 独立审查：几何、负对照、启动回归和原始配对轨迹重算为通过；这不等于 DETECTION 通过，也不等于 V0.8
- 仍缺的完整证据包括：前向速度可观性、完整的联合源协方差/标定/HPL、独立外场转移，以及 DETECTION

### 4.2 关键指标（种子 900，`7246680` / `403e788` 审计中的原生 after / baseline 臂）

来源：`7246680` 交付的 `budget.json`，并在 `403e788` 的审计报告中被复测确认，不是口头估计。仿真配置与审计脚本以交付记录为准。

| 窗口 | 水平 RMSE | 垂直 RMSE | 水平最大误差 | 水平 SSE 占比 |
|---|---:|---:|---:|---:|
| GNSS 可用段 | 0.866504 m | 0.803878 m | 1.714647 m | 0.6050% |
| 30 s 中断（60–90 s） | 1.612060 m | 0.542102 m | 2.594549 m | 1.0452% |
| 60 s 中断（120–180 s） | 11.057185 m | 0.597053 m | 27.843559 m | **98.3498%** |
| 全程 overall | 7.049255 m | 0.678215 m | 27.843559 m | 100% |

说明：长中断（120–180 s）独占约 **98.35%** 的水平误差平方和，是当前误差预算的主要矛盾。同一次审计在传感器配对臂上，三个种子的长中断/全程水平误差相对修改前略有变差，因此**没有做精度晋升**。

演示视频（约 115 s）在提交 `ec188f9` 时于终端界面录制（本仓库没有独立 Web UI），当时种子 900 的全程水平 RMSE 同为 7.049 m、最大 27.844 m。其后仍有启动协方差等审计提交，但上述 after 臂全程数字与录像一致。视频附在 GitHub Release `status-20261202`（pre-release）。

README 里还有更早批次的仿真 / KITTI / i2Nav 对照表（例如相关膨胀、ACI v1–v3、欺骗检测）。那些是对应章节脚本的历史复现结果，不要和上面这条种子 900 方案审计混成「已经全面优于某基线」的新结论。

### 4.3 测试

默认套件：`python -m pytest -q`（`testpaths = tests`）。

本快照在云电脑上对独立 worktree 跑默认套件（源码树内无 i2Nav 原始 npz，该数据按规定不入库）：

- 在父提交 `7246680` 上：`801 passed, 2 skipped in 108.64s`，退出码 0。
- rebase 到当前 `origin/main`（`403e788` + 本文档提交）之后再跑：**802 passed, 2 skipped in 126.41s（0:02:06），退出码 0。** 多出的 1 项来自 `403e788` 新增的轮速时间表审计测试。

跳过项相同：`tests/test_i2nav.py`（i2Nav npz not prepared, raw data not in repo）、`tests/test_range_coupling.py`（i2Nav ADIS16465 data not prepared）。这两项在具备本地 i2Nav 数据时才可能执行；`403e788` 的内部交付在那种环境下记过 `804 passed in 125.06s`。以本快照在纯源码树上的 **802 passed, 2 skipped** 为准。

另外已核对：`python -m ccgins.cli --help` 可用。

## 5. 已知不足与下一步

- **DETECTION FAIL，confirmed_v08=false**。在重新登记协议并在全新种子上通过 DETECTION 之前，不能宣布 V0.8。是否跑 DETECTION 下一轮由项目负责人决定。
- 方案审计仍是 `MID_AUDIT`：前向速度可观性、联合源协方差/标定/HPL、独立外场转移和 DETECTION 证据不完整。
- 长中断占水平 SSE 约 98%，是精度改进的首要矛盾；启动协方差修复没有晋升精度。
- README「局限性」仍然成立，其中包括但不限于：KITTI 的 GNSS 是合成的；KITTI / i2Nav 测试规模有限；仿真零样本网络不能直接用于实车；ZUPT/轮速默认关闭且缺少充分实测轮速精度结论；安装角与地球自转未作为滤波状态；DR-CUSUM 在真实 RTK 上并不优于 NIS-CUSUM；一致性（覆盖率）在不少设置下仍不达标。
- `pyproject.toml` 版本是 0.1.0，不要把它读成 V0.8。

## 6. 开发方式

开发和验证在**云电脑**上完成。自动化驱动按阶段做方案审计：先对照误差预算找几何或因果缺陷，再改代码、跑回归，并由独立审查核对证据（配对轨迹、负对照、是否允许精度晋升）。审查通过只说明该切片的证据成立，**不会**因此把 `confirmed_v08` 改写成 true。指标必须来自实际运行；失败的 DETECTION 如实记录。密钥、令牌和账号不入库。本文对应的文档提交为自审。

## 7. 快速上手

需要 Python 3.10+。下面安装与帮助命令在本快照准备时核对过仓库布局；完整测试以第 4.3 节实测为准。

```bash
git clone https://github.com/mcclennykrahn/cc-gins.git
cd cc-gins
python -m venv .venv && . .venv/bin/activate
pip install -e .
pip install numpy scipy pandas matplotlib pyyaml tqdm pytest torch

python -m pytest -q

# 配置驱动的仿真（示例；默认有色 GNSS 配置见 README）
python -m ccgins.cli run --config configs/example_sim.yaml --out results/demo_run
# 安装后也可使用 console script：ccgins run --config ... --out ...
```

实时流式接口示例见 README「实时流式导航」。历史实验复现命令和结果路径也在 README 各节。

## 8. 相关文档

- [README.md](../README.md) — 主路径、已实现表、历史实验数字、局限性
- [docs/literature_review.md](literature_review.md)、[docs/project_proposal.md](project_proposal.md)、[docs/proposal_alignment_matrix.md](proposal_alignment_matrix.md)
- 仓库内 `docs/scheme_*_audit.md` 与 `docs/reports/` — 各切片审计
- GitHub Release（pre-release）：进度快照 `status-20261202`（源码包与演示视频）
