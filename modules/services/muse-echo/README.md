# Muse Echo USB 接続

> **役割**: Echo の USB 再接続後に VOICEVOX への ADB 転送を復旧する。
> **対象ホスト**: Mac
> **対になる実装**: なし
> **注意**: Echo のシリアル番号と ADB のパスは `reconnect.sh` に固定されている。

ログイン中は 10 秒ごとに Echo の接続を確認し、ポート 50021 の転送を設定する。VOICEVOX エンジンは別途起動する。
