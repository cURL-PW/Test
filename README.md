# Video Manager

PyQt6を使用したデスクトップ動画管理アプリケーションです。

## モダンUI

- **デザイントークン方式のテーマシステム** (`theme.py`) - ダーク/ライトの全カラーを一元管理し、アプリ全体（ダイアログ含む）に統一適用
- **ヘッダーバー** - 丸型検索ボックス、セグメント式のグリッド/リスト切替、アイコンボタン（更新・タグ・統計）を1列に集約
- **サイドバー** - セクション見出し（SMART COLLECTIONS / PLAYLISTS / FOLDERS）とアイコン付き項目
- **動画カード** - 角丸サムネイル、再生時間バッジ、お気に入り★、視聴進捗バーをオーバーレイ表示
- **プレイヤー** - メディア向けのダーク固定コントロールバー（アプリテーマに依存しない）

## 機能

### 基本機能
- **複数フォルダ対応** - 複数のフォルダを登録して動画ライブラリを構築
- **サブフォルダ対応** - フォルダ追加時に再帰的スキャンが可能
- **サムネイル表示** - 動画のサムネイルを自動生成して表示
- **表示モード切替** - グリッド表示とリスト表示を切り替え可能
- **再生時間表示** - 各動画の再生時間を自動取得して表示
- **検索機能** - ファイル名でリアルタイム検索
- **高度な検索** - 再生時間、解像度、ファイルサイズで絞り込み
- **ソート機能** - 名前/再生時間/追加日時/お気に入りでソート
- **お気に入り** - 動画にスターを付けて素早くアクセス
- **タグ管理** - タグを事前登録し、動画ごとに複数のタグを割り当て可能
- **自動タグ付け** - ファイル名やフォルダ名から、登録済みのタグを自動で割り当て
- **画像タグ付け（WD14 Tagger）** - 動画から等間隔にフレームを切り出し、WD14 Tagger で認識したタグを自動で付与
- **タグフィルタリング** - タグで動画を絞り込み検索
- **ドラッグ＆ドロップ** - フォルダや動画ファイルをD&Dで追加

### 内蔵プレイヤー
- **内蔵動画プレイヤー** - アプリ内で直接動画を再生
- **視聴進捗保存** - 途中で止めた位置を自動保存
- **レジューム再生** - 前回の位置から再生を再開
- **シークバー** - 任意の位置にジャンプ
- **音量調整** - 音量スライダーとミュート機能
- **再生速度変更** - 0.25x〜2.0xの速度調整
- **A-Bリピート** - 指定区間をループ再生
- **スクリーンショット** - 再生中のフレームを画像として保存
- **字幕対応** - SRT/VTT/ASS/SSA字幕ファイルの読み込み

### プレイリスト
- **プレイリスト作成** - 動画をまとめて管理
- **プレイリストに追加** - 右クリックメニューから追加
- **順序変更** - プレイリスト内の動画を並び替え

### スマートコレクション
- **条件ベースの自動分類** - 再生時間、解像度、ファイルサイズ、追加日時で自動分類
- **例**: 「4K動画」「1時間以上」「最近追加」など

### 再生履歴・統計
- **再生履歴** - 最近再生した動画の履歴を表示
- **最近追加** - 最近ライブラリに追加した動画を表示
- **再生回数** - 各動画の再生回数を記録
- **統計ダッシュボード** - ライブラリの統計情報を表示
  - 総動画数、総再生時間、総容量
  - お気に入り数、タグ数、フォルダ数
  - 過去7日間の再生数

### データ管理
- **重複検出** - ファイルハッシュで重複動画を検出・管理
- **リンク切れチェック** - 存在しない動画ファイルを検出・削除
- **エクスポート/インポート** - ライブラリデータのバックアップ・復元

### 設定・カスタマイズ
- **テーマ切替** - ダークモード/ライトモードを選択
- **サムネイルサイズ調整** - グリッド表示のサムネイルサイズを変更
- **ウィンドウ状態保存** - ウィンドウサイズと位置を記憶

## 必要要件

- Python 3.10以上
- PyQt6
  - 内蔵プレイヤー用の QtMultimedia は PyQt6 本体に含まれています
- OpenCV (opencv-python)
- onnxruntime（画像タグ付け用。Windows では DirectML 版の onnxruntime-directml）

## インストール

```bash
# リポジトリをクローン
git clone <repository-url>
cd video_manager

# 依存パッケージをインストール
pip install -r video_manager/requirements.txt
```

## 使い方

### 起動

```bash
python run_video_manager.py
```

### 基本操作

| 操作 | 方法 |
|------|------|
| フォルダ追加 | File → Add Folder または左パネルの「+」ボタン |
| 表示モード切替 | ツールバーの「Grid View」/「List View」 |
| 動画再生 | 動画をダブルクリック または Enter |
| 検索 | 検索ボックスに入力（Ctrl+F でフォーカス） |
| 高度な検索 | Library → Advanced Search |
| ソート | Sort ドロップダウンで選択 |
| お気に入り追加 | 動画選択後「★」ボタン または F キー |
| タグ登録 | Tools → Manage Tags |
| 自動タグ付け（ファイル名） | Tools → Auto-Tag Selected Video from Filename |
| 画像タグ付け（選択中の動画） | Tools → Image-Tag Selected Video (WD14) または Ctrl+T |
| 画像タグ付け（表示中の全動画） | Tools → Image-Tag All Videos in View (WD14) |
| 画像タグ付けの設定 | Tools → Image Tagger Settings... |
| スマートコレクション | Library → New Smart Collection |
| プレイリスト | Library → Manage Playlists |
| 重複検出 | Library → Find Duplicates |
| 設定 | File → Settings |

### 画像タグ付け（WD14 Tagger）

動画の先頭と末尾 5% を除いた範囲から、動画の長さに応じた枚数のフレームを等間隔で切り出し、
[SmilingWolf の WD14 Tagger](https://huggingface.co/SmilingWolf) で推論してタグを付けます。

- 初回実行時にモデル（`model.onnx` と `selected_tags.csv`）を Hugging Face から
  `~/.video_manager/models/<モデル名>/` にダウンロードします（約 300 MB〜1.2 GB）。
- 各フレームでしきい値を超えたタグのうち、「Min. share of frames」で指定した割合以上の
  フレームに出てきたものだけを採用します。一瞬だけ映ったものによる誤検出を抑えられます。
- タグ名は Danbooru 形式の `_` を空白に置き換えて登録します（例：`long_hair` → `long hair`）。
  まだ無いタグは自動で作成されます。
- 切り出す枚数は「5 分に 1 枚、ただし最低 10 枚・最大 60 枚」が既定です
  （50 分までの動画は 10 枚、2 時間の動画は 24 枚）。
- Windows では `requirements.txt` から DirectML 版の onnxruntime が入り、GPU で推論します。
  GPU で動かせなかった場合は CPU で実行し、その旨を表示します。
  以前に通常版の `onnxruntime` を入れていた場合は、先に削除してから入れ直してください
  （両方入っていると DirectML が使えません）。

  ```bash
  pip uninstall -y onnxruntime
  pip install -r video_manager/requirements.txt
  ```

| 設定項目 | 既定値 | 内容 |
|----------|--------|------|
| Tagger | wd-vit-tagger-v3 | 使用するモデル |
| Device | Auto | 推論に使うデバイス（Auto / DirectML / CUDA / CPU） |
| Interval | 5 min | 何分ごとに 1 枚切り出すか（0 にすると常に Min. frames の枚数） |
| Min. frames per video | 10 | 1 本あたりの最低枚数 |
| Max. frames per video | 60 | 1 本あたりの最大枚数 |
| Min. share of frames | 0.20 | タグを採用するのに必要な、検出フレームの割合 |
| General tags | 0.35 | 一般タグのしきい値 |
| Character tags | 0.85 | キャラクタータグのしきい値 |
| Add rating tag | オフ | `rating:general` などのレーティングタグを付けるか |

### キーボードショートカット

#### ライブラリ画面

| キー | 操作 |
|------|------|
| `Ctrl+F` | 検索ボックスにフォーカス |
| `Ctrl+Shift+F` | 高度な検索を開く |
| `Ctrl+O` | フォルダを追加 |
| `Ctrl+,` | 設定を開く |
| `Ctrl+1` | グリッド表示 |
| `Ctrl+2` | リスト表示 |
| `Ctrl+T` | 選択中の動画を画像タグ付け（WD14） |
| `Enter` | 選択中の動画を再生 |
| `Delete` | 選択中の動画をライブラリから削除 |
| `F` | お気に入りのON/OFF切替 |
| `Escape` | 検索をクリア |

#### 内蔵プレイヤー

| キー | 操作 |
|------|------|
| `Space` | 再生/一時停止 |
| `←` | 5秒戻る |
| `→` | 5秒進む |
| `↑` | 音量を上げる |
| `↓` | 音量を下げる |
| `M` | ミュートON/OFF |
| `,` | 再生速度を下げる |
| `.` | 再生速度を上げる |
| `[` | A点を設定 |
| `]` | B点を設定 |
| `L` | A-Bリピート切替 |
| `S` | スクリーンショット |
| `Escape` | プレイヤーを閉じる |

### コンテキストメニュー

動画を右クリックすると以下の操作が可能です：

- **Play (External)** - 外部プレイヤーで再生
- **Play (Built-in Player)** - 内蔵プレイヤーで再生
- **Resume from...** - 前回の位置から再開
- **Add to Favorites / Remove from Favorites** - お気に入り切替
- **Add to Playlist** - プレイリストに追加
- **Open Containing Folder** - 動画のあるフォルダを開く
- **Remove from Library** - ライブラリから削除

フォルダを右クリック:

- **Rescan Folder** - フォルダを再スキャン
- **Rescan with Subfolders** - サブフォルダ含めて再スキャン
- **Remove Folder** - フォルダをライブラリから削除

## 対応動画形式

- MP4, AVI, MKV, MOV, WMV, FLV, WebM
- M4V, MPEG, MPG, 3GP, OGV

## 対応字幕形式

- SRT, VTT, ASS, SSA

## データ保存場所

アプリケーションデータは以下に保存されます：

```
~/.video_manager/
├── videos.db        # データベース（SQLite）
├── thumbnails/      # サムネイルキャッシュ
├── models/          # 画像タグ付け用モデル
└── screenshots/     # スクリーンショット保存先
```

## プロジェクト構成

```
video_manager/
├── __init__.py           # パッケージ初期化
├── main.py               # エントリーポイント
├── main_window.py        # メインウィンドウUI
├── database.py           # SQLiteデータベース操作
├── video_utils.py        # サムネイル生成・動画情報取得
├── auto_tagger.py        # フレーム切り出しと WD14 Tagger による推論
├── requirements.txt      # 依存パッケージ
└── widgets/
    ├── __init__.py       # ウィジェットパッケージ
    ├── video_item.py     # 動画表示ウィジェット
    ├── tag_widget.py     # タグ管理ウィジェット
    ├── flow_layout.py    # タグを折り返して並べるレイアウト
    ├── video_player.py   # 内蔵ビデオプレイヤー
    ├── statistics_dialog.py  # 統計ダッシュボード
    ├── auto_tag_dialog.py    # 画像タグ付けのワーカーと設定画面
    └── dialogs.py        # 各種ダイアログ
```

## ライセンス

MIT License
