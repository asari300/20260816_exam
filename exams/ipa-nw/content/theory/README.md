# ネットワークスペシャリスト試験 午前Ⅱ 学習教材（Markdown版）

令和3〜7年度 午前Ⅱの過去問を一次資料として作成した基礎理論。

HTML版は `../../../../site/ipa-nw/index.html`、Ankiデッキは `../../../../dist/ipa-nw/` にある。

## 目次

- [公式集](00-formulas.md)
- [物理層・イーサネット・VLAN・スパニングツリー](01-nw-ethernet.md) — ネットワーク分野の出題の地図・OSI参照モデル・ツイストペアと光ファイバ・Automatic MDI/MDI-X・CSMA/CD・イーサネットフレーム・L2スイッチ・VLAN（802.1Q）・スパニングツリー（STP/RSTP/MSTP）
- [無線LAN・移動体通信・WAN・SDN](02-nw-wireless-wan.md) — IEEE 802.11規格と周波数帯・OFDM・変調方式・無線LANの暗号化とIEEE 802.1X・EAP方式・5Gとローカル5G・PPP・RADIUS・MPLS・OpenFlow
- [IPアドレス・ICMP・IPv6・マルチキャスト](03-nw-ip.md) — IPv4ヘッダ・アドレスの種類とホストに使えないアドレス・サブネットとVLSM・経路集約・ARP・ICMPメッセージ・IPv6と近隣探索・DHCP・IPv4マルチキャストとIGMP
- [ルーティングプロトコル（RIP・OSPF・BGP）](04-nw-routing.md) — IGPとEGP・距離ベクトルとリンクステート・RIP-1/RIP-2/RIPng・OSPFのエリアとコスト・OSPFv3・BGP-4とAS・プロトコルの比較表・VRRP
- [TCP・UDP・アプリケーション層プロトコル](05-nw-transport-app.md) — ポート番号・TCPの3ウェイハンドシェイクと状態遷移・シーケンス番号・輻輳制御・MSS・UDP・DNSのリソースレコード・HTTP（GET/POST）・FTP（PORT/PASV）・SMTP・WebDAV・マッシュアップ・MQTT/CoAP・SIP/RTP
- [トラフィック理論・性能・音声品質・ネットワーク管理](06-nw-design.md) — 呼量（アーラン）と呼損率・最大フロー最小カット・伝送時間とスループット・ビット誤り率・M/M/1待ち行列・VoIPのペイロード計算とMOS/R値・QoS（ポリシング・シェーピング）・SNMPとRMON
- [セキュリティ](07-security.md) — 暗号とデジタル署名・TLS・前方秘匿性・IPsec（AH/ESP・トンネルモード）・VPN・DNSSECとDNS攻撃対策・メール認証（SPF/DKIM/DMARC/OP25B）・DRDoS・IDS/IPS・マルウェア・各種攻撃手法・フォレンジックス
- [システム構成要素](08-system.md) — 稼働率（直列・並列・二重化の逆算）・MTBFとMTTRを改善する機能・待ち行列M/M/1・クラウドのサービスモデル（FaaS）・ネットワーク機器の冗長化
- [コンピュータ構成要素](09-computer.md) — キャッシュメモリの書込み方式（ライトスルーとライトバック）・PCI Expressの世代比較・メモリインタリーブ・量子アニーリング・CPIと実行時間の計算
- [システム開発技術](10-kaihatsu.md) — POSAのアーキテクチャパターン（ブローカー）・ステージング環境・フールプルーフとフェールセーフ・バグトラッキング・SysML・FTAとFMEA・リバースエンジニアリングと再生技術
- [ソフトウェア](11-software.md) — ジョブのスケジューリング方式（到着順・優先度・ラウンドロビン）とターンアラウンドタイムの求め方

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
