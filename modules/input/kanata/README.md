# Kanata キーボードリマッパー設定・キーマップ詳細

> **役割**: NixOS / WSL のキーボードリマップ (SandS・IME 切替・CapsLock 改修)。OS ごとの実装方式の違いもここに整理
> **注意**: NixOS は [linux.kbd](linux.kbd)、WSL は [windows.kbd](windows.kbd) で、それぞれ完結した設定。片方を変えたら、もう片方と [Karabiner](../karabiner/README.md) (Mac) / [AutoHotkey](../ahk/main.ahk) も確認し、このドキュメントも直す

## 対象OS・実装方式の違い (重要)

| ホスト | 設定 | WM修飾子 | 連携するWM | 動かし方 |
| :--- | :--- | :--- | :--- | :--- |
| **NixOS** | [linux.kbd](linux.kbd) | `M-` (Super) | [Hyprland](../../wm/hyprland/README.md) | [configuration.nix](../../../hosts/nixos/configuration.nix) の `services.kanata` |
| **WSL** | [windows.kbd](windows.kbd) | `A-` (Alt) | [komorebi](../../wm/komorebi/README.md) | [wsl.nix](wsl.nix) が配置し、Windows 側でネイティブに動く |

macOS は Kanata ではなく [Karabiner-Elements](../karabiner/README.md) を使います。Kanata は起動時にしかデバイスを掴まず、外付けキーボードの後付け接続や再起動後の接続順に弱かったためです。キー割り当ての意味はこのドキュメントと同じです。

2つの設定で送る信号が違うところ:

| 操作 | NixOS | WSL | 理由 |
| :--- | :--- | :--- | :--- |
| Alt+Q | `Super+Shift+W` | `Alt+Shift+Q` | WM 側のキーバインドに合わせる |
| Alt+Space | `Super+D` | `Alt+Space` | Windows は OS 標準の Alt+Space を通す |
| Alt+Tab | `Super+Tab` | 変換しない | Windows は Alt を押したままにし、OS 標準の連続切り替えを使う |
| Alt+Ctrl+HJKL | `Super+Alt+HJKL` | `Ctrl+Alt+HJKL` | WM修飾子の違い |
| 英数 / かな | `muhenkan` / `henkan` | AHK の `ime-off.ahk` / `ime-on.ahk` を呼ぶ | Windows の IME 制御には Win32 API (`ImmSetOpenStatus`) が必要で、kanata 単体ではできない (`danger-enable-cmd` が必要) |
| CapsLock の監視キー | `caps` | `f13` | WSL の実機は、レジストリの Scancode Map で CapsLock を F13 として送出する |

### WSL の補足

WSL 上のプロセスは Windows の物理キーボードを掴めないため、Windows 用の kanata を Windows 側で直接起動します。以前は [AutoHotkey](../ahk/main.ahk) が SandS / CapsLock / Alt-IME 切り替えを実装していましたが、`Key & Key` の取りこぼしで「押されっぱなし」になる不具合があり、kanata へ移しました。AHK 側の実装も残してあり、kanata の稼働中は自動で無効になります (`main.ahk` の `KanataActive()`)。kanata を終了するだけで AHK の実装に戻せます。

### 構文の確認

`kanata --check --cfg <設定ファイル>` で、どの OS でも両方の構文を確認できます (`windows.kbd` には `cmd` 機能付きの kanata が必要)。

```bash
nix shell --inputs-from . nixpkgs#kanata-with-cmd -c kanata --check --cfg modules/input/kanata/linux.kbd
nix shell --inputs-from . nixpkgs#kanata-with-cmd -c kanata --check --cfg modules/input/kanata/windows.kbd
```

下記の「2. 窓操作の最適化」の表は、`Super + ...` の**NixOS向けの表記**です。

---

## 特徴的な独自仕様 (Core Concepts)

Kanata をバックグラウンドサービスとして稼働させることで、**OS依存・WM依存のない、あらゆる環境で完全に統一されたキー体験** を実現します。
特に、**「キーボードのホームポジション（手を置く基本位置）から一切手を動かさない」** ことを極限まで追求したキーマッピング設計になっています。

---

## 1. ホームポジション専用：SandS & Vimナビゲーション (Nav-Layer)

スペースキー長押しによって、キーボードが瞬時に「超高速カーソル操作・テキスト編集レイヤー」へと変貌します（SandS: Space and Shift）。

* **スペース単押し**: 通常通り `スペース` を入力します。
* **スペース長押し (Hold) + 他のキー**: ナビゲーションレイヤーへ移行します。

### スペース長押し中のキーマッピング一覧

| キー | 割り当てられた操作 | 説明 |
| :---: | :---: | :--- |
| **`H`** | **`Left` (←)** | 左に1文字移動 (Vimスタイル) |
| **`J`** | **`Down` (↓)** | 下に1行移動 (Vimスタイル) |
| **`K`** | **`Up` (↑)** | 上に1行移動 (Vimスタイル) |
| **`L`** | **`Right` (→)** | 右に1文字移動 (Vimスタイル) |
| **`A`** | **`Home`** | 行頭（一番左）にジャンプ |
| **`E`** | **`End`** | 行末（一番右）にジャンプ |
| **`U`** | **`Ctrl + Z`** | 直前の操作を取り消す (**Undo / 元に戻す**) |
| **`B`** | **`Backspace`** | 1文字左側を削除する (**バックスペース**) |
| **`X`** | **`Delete`** | 1文字右側（カーソル上）を削除する (**デリート**) |

---

## 2. 窓操作の最適化：Alt長押し連携 (Alt-Layer)

左右の `Alt` キーを長押ししながらアルファベットを押すことで、ウィンドウ操作機能を `Alt` キー単体の修飾で発動させることができます（NixOS では `Super`、WSL では `Alt` と組み合わせた信号に変換しています。違いは前述の「対象OS・実装方式の違い」を参照）。

* **Alt単押し**: IMEのオン/オフ切り替え（以下参照）。
* **Alt長押し (Hold) + 他のキー**: Altレイヤー（ウィンドウ操作層）へ移行します。

### Alt長押し中のキーマッピング一覧

信号に WM 側が何を割り当てるかは、ホストごとに変わります。**発動するアクションの正はホストごとのドキュメントを見てください**：NixOSは[Hyprland](../../wm/hyprland/README.md)、WSLは[komorebi](../../wm/komorebi/README.md)、macOSは[AeroSpace](../../wm/aerospace/README.md)。

起動系のキー (`N`=Neovim、`Y`=Yazi、`V`=Vivaldi) は3ホストで意味が揃うように統一済みです。`D`と`B`は逆に「無理に意味を揃えない」方針にしており、`B`はどのホストでも未使用，`D`はホストごとに個別の(既存の別キーと重複する)動作のままにしています。

| キー | 実際に送信される信号 |
| :---: | :--- |
| **`SPACE`** | `Super + D` |
| **`T`** | `Super + Shift + Space` |
| **`D`** | `Super + T` |
| **`Return`** | `Super + Enter` |
| **`TAB`** | `Super + Tab` |
| **`Q`** | `Super + Shift + W` |
| **`F`** | `Super + F` |
| **`V`** | `Super + V` |
| **`M`** | `Super + M` |
| **`,`** | `Super + ,` |
| **`/`** | `Super + /` |
| **`H / J / K / L`** | `Super + HJKL` |
| **`U / I / O / P`** | `Super + UIOP` |
| **`S / A`** | `Super + S / A` |
| **`[1~9]`** | `Super + [1~9]` |

### Alt + Ctrl 長押し中 (`alt-ctrl-layer`) のキーマッピング

`Alt` を先に押し続けてから `Ctrl`（`CapsLock` 長押しまたは物理 `Ctrl`）を同時押ししたときに入ります。

| キー | 実際に送信される信号 | 用途 |
| :---: | :--- | :--- |
| **`Q`** | `Ctrl + Alt + Shift + Q` | Moonlight ストリーミング切断（`Alt` 層に素の Alt が無いことの回避） |
| **`H / J / K / L`** | `Super + Alt + HJKL` | NixOS は `L` だけ使用 (画面ロック)。WSL は割り当てなし |

---

## 3. Mac風・快適日本語入力 (IME Integration)

左右のキー単押し（タップ）に、快適な日本語入力切り替え（英数 / かな）をバインドしています。

* **左Alt単押し (Tap)**: IMEを **オフ（英語入力）** に変更します。
* **右Alt単押し (Tap)**: IMEを **オン（日本語入力）** に変更します。
* **長押し時 (Hold)**: `Alt-Layer` ウィンドウ操作ショートカット用の修飾キーとして機能します。

これにより、現在の入力状態を気にすることなく、「日本語を書きたいときは右Altを叩いてから打つ」「英語を書きたいときは左Altを叩いてから打つ」という無意識かつストレスフリーなタイピングが可能です。

---

## 4. CapsLockの徹底改修 (Caps-to-Control)

普段ほとんど使用しないにもかかわらず、Aの横という特等席に配置されている `CapsLock` キーを、最も頻繁に使うキーへと変更します。

* **CapsLock単押し (Tap)**: **`Escape` (エスケープ)** として機能します。
* **CapsLock長押し (Hold)**: **`Left Control`** として機能します。

これによって、Vim などのノーマルモード移行（Escキー）がホームポジションから離れることなく行えるようになり、さらに `Ctrl + C` などのショートカットの入力負荷が劇的に低減します。

---

## 5. Windows専用の補完: AutoHotkey (modules/input/ahk)

kanataはクロスプラットフォームだが，WezTermとの連携やExplorer統合(Everything検索)等，kanataだけでは実現できない機能があるため，`modules/input/ahk/main.ahk` をAutoHotkeyの実行ファイルとして併用している。役割としてはkanataと同じ「キーボードリマップ」層に属するため`modules/input/`配下に置いているが，実装はWindows専用。

* エントリポイントは `main.ahk` の1つのみ。komorebi固有のホットキー定義 (`modules/wm/komorebi/komorebi.ahk`、[komorebi.md](../../wm/komorebi/README.md) 参照) はここから絶対パスで `#Include` される
* IME制御関数 (`ImmGetDefaultIMEWnd` 等のWin32 API呼び出し) は `modules/input/ahk/lib/ime_functions.ahk` に切り出している。kanataからも `cmd` アクション経由で `ime-off.ahk`/`ime-on.ahk` (同ライブラリを使う一発実行スクリプト) が呼ばれる
* `sync-win` が `~/.config/ahk` 配下をまるごと Windows の `Tools\Customization\` へコピーする
* SandS/CapsLock/Alt-IME切り替えの実装自体は上記の通りkanataへ移行済みだが、main.ahk側にも同等のコードを残してあり、kanataが起動していない間は自動的に有効化される (`KanataActive()`)。ロールバックはkanataのプロセスを終了するだけでよい

---

## 関連ファイル

| ファイル | 役割 |
| :--- | :--- |
| [linux.kbd](linux.kbd) | NixOS 用のキー割り当て |
| [windows.kbd](windows.kbd) | WSL (Windows 側) 用のキー割り当て |
| [wsl.nix](wsl.nix) | Windows 用バイナリと設定の配置 |
| `modules/input/ahk/main.ahk` | WSL/Windows向けの別実装 |
