# cmd_vel_safety_filter

![ROS 2 CI Test](https://github.com/YuuKoizumii/cmd_vel_safety_filter/actions/workflows/test.yml/badge.svg)

移動ロボット向けの速度指令（`Twist`）を安全に整形して出力する ROS 2 パッケージです。  
上位ノード（テレオペ・ナビゲーション等）からの急激な速度指令や異常値、通信途絶からロボットを保護します。

## 主な機能

- **速度リミッタ**: 並進速度・角速度を許容範囲内に制限（クランプ）します。
- **加減速スムーザ**: 1ステップあたりの速度変化量を制限し、急発進・急停止によるスリップや転倒を防ぎます。
- **デッドマンタイムアウト**: 一定時間 `/cmd_vel_raw` が届かない場合、自動で滑らかに減速停止します。
- **緊急停止（E-Stop）**: `/emergency_stop` に `true` を受信すると、スムージングを介さず即座に速度 `0.0` を出力します。
- **異常値ガード**: `NaN` や `Inf` を含む不正な指令を検知した場合、即座に停止します。

## 動作確認環境・必要なソフトウェア

- **OS**: Ubuntu 24.04 LTS
- **ROS 2 ディストリビューション**: ROS 2 Jazzy Jalisco
- **ROS 2 以外の必要なソフトウェア**: Python 3.12（標準ライブラリのみ使用。追加の外部 Python ライブラリは不要）
- **テスト実行に必要なパッケージ**: `python3-pytest`

## ノードとトピック

### ノード

| ノード名 | 説明 |
|---|---|
| `safety_filter` | `/cmd_vel_raw` と `/emergency_stop` を購読し、安全処理後の速度指令と状態を一定周期で配信するノード |

### トピック

| 方向 | トピック名 | メッセージ型 | 説明 |
|---|---|---|---|
| Subscribe | `/cmd_vel_raw` | `geometry_msgs/msg/Twist` | フィルタ前の速度指令入力（`linear.x`, `angular.z` を使用） |
| Subscribe | `/emergency_stop` | `std_msgs/msg/Bool` | 緊急停止指令（`true`: 即時停止 / `false`: 解除） |
| Publish | `/cmd_vel` | `geometry_msgs/msg/Twist` | 安全制限・スムージング済みの速度指令出力 |
| Publish | `/safety_status` | `std_msgs/msg/String` | 現在のフィルタ状態（`IDLE` / `OK` / `SMOOTHING` / `CLAMPED` / `TIMEOUT` / `ESTOP` / `INVALID_INPUT`） |

### パラメータ

| パラメータ名 | デフォルト値 | 説明 |
|---|---|---|
| `max_linear_vel` | `0.5` | 最大並進速度 [m/s] |
| `max_angular_vel` | `1.0` | 最大角速度 [rad/s] |
| `max_linear_accel` | `0.5` | 最大並進加速度 [m/s²] |
| `max_angular_accel` | `1.5` | 最大角加速度 [rad/s²] |
| `cmd_timeout` | `0.5` | 通信途絶と判定するタイムアウト時間 [s] |
| `publish_rate` | `20.0` | `/cmd_vel` および `/safety_status` の配信周期 [Hz] |

## 使い方

### 1. ノードの起動

通常起動（デフォルトパラメータ）:
```bash
ros2 run cmd_vel_safety_filter safety_filter
```

パラメータを指定して起動する場合:
```bash
ros2 run cmd_vel_safety_filter safety_filter --ros-args -p max_linear_vel:=0.3 -p cmd_timeout:=1.0
```

launch ファイルから起動する場合:
```bash
ros2 launch cmd_vel_safety_filter safety_filter.launch.py
```

### 2. 動作の確認

別の端末で出力トピックを監視します。
```bash
ros2 topic echo /cmd_vel
```
```bash
ros2 topic echo /safety_status
```

さらに別の端末から、上限を超える速度指令（例: `linear.x = 2.0`）を送信します。
```bash
ros2 topic pub -r 10 /cmd_vel_raw geometry_msgs/msg/Twist "{linear: {x: 2.0}, angular: {z: 0.0}}"
```
- `/cmd_vel` の `linear.x` が `0.0` から徐々に増加し、上限 `0.5` で制限されることを確認できます。
- `/safety_status` には `CLAMPED` と出力されます。
- 送信を `Ctrl+C` で止めると、`0.5` 秒後に `/safety_status` が `TIMEOUT` になり、速度が `0.0` まで滑らかに減速します。

緊急停止の確認:
```bash
ros2 topic pub --once /emergency_stop std_msgs/msg/Bool "{data: true}"
```
- `/safety_status` が `ESTOP` になり、`/cmd_vel` が即座に `0.0` になります。解除する場合は `data: false` を送信してください。

## テストの実行

ワークスペースのルートで以下を実行します。

```bash
colcon test --packages-select cmd_vel_safety_filter
colcon test-result --verbose
bash src/cmd_vel_safety_filter/test/test.bash
```

## ライセンス・著作権

- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Yuu Koizumi
