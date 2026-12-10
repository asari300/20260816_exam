# 情報処理安全確保支援士試験 午前Ⅱ 学習教材（Markdown版）

令和5〜7年度（春期・秋期。令和5年度は秋期のみ） 午前Ⅱの過去問を一次資料として作成した基礎理論。

HTML版は `../../../../site/ipa-sc/index.html`、Ankiデッキは `../../../../dist/ipa-sc/` にある。

## 目次

- [公式集](00-formulas.md)
- [出題の地図と暗号の基礎](01-sc-crypto.md) — セキュリティ分野（5年81問）の出題の地図・共通鍵暗号/公開鍵暗号/ハイブリッド・ハッシュとSHA-2・MAC・デジタル署名・鍵交換と前方秘匿性・情報理論的安全性とワンタイムパッド・量子暗号とPQC・CRYPTRECとFIPS 140-3
- [PKI・デジタル証明書・電子署名](02-sc-pki.md) — PKIの構成要素（CA・RA・VA・IA）・CPとCPS・X.509証明書とチェーン・CRLとOCSP・DNS CAA・証明書の透明性・EV/DV/OV・XML署名（エンベローピング/エンベロープド/デタッチ）・CMSとS/MIME
- [認証・認可・SSO](03-sc-auth.md) — 認証の3要素と多要素認証・生体認証と認証デバイス・パスワード攻撃（総当たり/辞書/リスト型/Pass the Hash）・FIDO2/WebAuthn/パスキー・SSOの方式・SAML・OAuth 2.0とOpenID Connect・Kerberos・AAAとRADIUS・IEEE 802.1X・NIST SP 800-63（Identity Proofing）・トランザクション署名
- [Webアプリケーションのセキュリティ](04-sc-web.md) — Webアプリの脆弱性（OSコマンドインジェクション・SQLインジェクション・XSS・CSRF・HTTPヘッダインジェクション・セッション管理・SSRF・クリックジャッキング）・Cookie属性・HSTS・Cache-Control・CSP・WAFとフォールスポジティブ
- [攻撃手法・マルウェア](05-sc-attack.md) — DoS/DDoS（SYNフラッド・Smurf・Ping of Death・Slowloris）・リフレクタ攻撃（DRDoS・NTP）・後方散乱・Mirai・クリプトジャッキング・ランサムウェア・ドメインフロンティング・コネクトバック・サイドチャネル攻撃（タイミング/電力解析）・テンペスト・AIへの攻撃（敵対的サンプル・モデルインバージョン）
- [DNSとメールのセキュリティ](06-sc-dns-mail.md) — DNSキャッシュポイズニングとカミンスキー攻撃・DNSSEC（RRSIG/DNSKEY/DS・信頼の連鎖）・DoH/DoT・オープンリゾルバ・SPF/DKIM/DMARC・OP25Bとサブミッションポート・S/MIME・PGP・SMTP over TLS・IMAPS
- [ネットワークセキュリティ](07-sc-netsec.md) — TLS 1.3（暗号スイート・ハンドシェイク・0-RTT）・DTLS・HTTPS/HSTS・IPsec（AH/ESP・IKE・トンネルモード）・VPN（L2TP/IPsec・SSL-VPN）・FW（パケットフィルタリング/ステートフル）・IDS/IPS（シグネチャ型/アノマリ型・インライン/ミラー）・DMZ・ゼロトラスト・CASB・CSPM・SASE
- [セキュリティ管理](08-sc-mgmt.md) — JIS Q 27000の用語（脅威・脆弱性・リスク特定/分析/評価/対応）・ISMSとPDCA・リスクアセスメントと4つのリスク対応・NISTサイバーセキュリティフレームワーク2.0・CSIRT/PSIRT/SOC/CERT・SIM3・ISMAP/ISMAP-LIU・NOTICE・JPCERT/CC・IPA・MITRE・NIST・ENISA
- [脆弱性管理・脅威情報・インシデント対応](09-sc-vuln-ops.md) — CVE/CWE/CPE/CCE/CVSS/SCAPの役割の違い・SBOM・脆弱性情報の公開（JVN・KEV）・MITRE ATT&CKとサイバーキルチェーン・STIX/TAXII・IoC・SIEM/SOAR/UEBA/EDR/XDR・フォレンジックスと証拠保全の順序（揮発性）
- [ネットワーク](10-sc-network.md) — DMZとFWのルール変更・サブネット分割・マルチキャストアドレス・DHCPとARPによる重複確認・IEEE 802.1XとRADIUS・無線LANのWPA3とEnhanced Open・ICMPのメッセージ・TCPヘッダ・HTTPのメソッドとステータスコード・Ajax・RIP-2とOSPF・コリジョンドメインとブロードキャストドメイン・スパニングツリー・ネットワークタップ
- [システム開発技術](11-sc-kaihatsu.md) — カオスエンジニアリング・DevOpsとInfrastructure as Code・GoFのデザインパターンとPOSA・形式手法・結合テストの方式（トップダウン/ボトムアップ/サンドイッチ/ビッグバン）・セキュアな開発（DevSecOps・脅威モデリング）
- [ソフトウェア開発管理技術](12-sc-kaihatsu-kanri.md) — アジャイル開発（スクラム・XP・ASD・FDD）・スクラムの役割とイベント・KPT・テスト駆動開発・レビュー技法（ウォークスルー・インスペクション）・開発支援ツール（Git・Jenkins・SonarQube・Snort）
- [データベース](13-sc-database.md) — データディクショナリ・外部キー（参照制約）・SQLの条件式（AND/OR・NOT EXISTS）・コミット処理とログ先行書込み・ACID特性・DBのセキュリティ（権限・暗号化・監査）
- [サービスマネジメント](14-sc-service.md) — JIS Q 20000-1:2020（SMS・内部監査・マネジメントレビュー・継続的改善の定義）・サービス可用性の計算・稼働率・課金方式（逓減課金）・インシデント/問題/変更管理・SLA・事業継続（RTO/RPO）
- [システム監査](15-sc-kansa.md) — システム監査基準（令和5年）とリスク・アプローチ（固有/統制/発見リスク）・監査計画の見直し・財務報告に係る内部統制のIT統制（全般統制と業務処理統制）・IT統制目標・特権IDとデータの直接修正の監査・監査技法
- [法務と関連法規](16-sc-homu.md) — 開発請負契約の著作権の帰属（請負人に帰属）・著作者人格権・職務著作・不正アクセス禁止法・個人情報保護法・サイバーセキュリティ基本法・電子署名法・刑法のコンピュータ犯罪・不正競争防止法（営業秘密）・能動的サイバー防御

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
