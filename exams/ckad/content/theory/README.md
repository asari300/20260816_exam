# Certified Kubernetes Application Developer CKAD 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/ckad/index.html`、Ankiデッキは `../../../../dist/ckad/` にある。

## 目次

- [公式集](00-formulas.md)
- [コンテナーイメージの定義・ビルド・変更（Containerfile・マルチステージ・タグ・save と load）](01-image-build.md) — イメージとレイヤー・Dockerfile と Containerfile の命令・ENTRYPOINT と CMD と Kubernetes の command／args・podman／docker の build・マルチステージ・タグとダイジェスト・save／load・既存イメージの変更・Kubernetes で使うときの設定
- [ワークロードの選び方・マルチコンテナー Pod・ボリューム（Deployment／DaemonSet／Job／CronJob・init／サイドカー／アンバサダー／アダプター・emptyDir と PVC）](02-workload-design.md) — Pod／Deployment／StatefulSet／DaemonSet／Job／CronJob の選び方と雛形・マルチコンテナーの4パターンと起動順・emptyDir／PVC／一時ボリュームの使い分けとアプリ側の書き方
- [デプロイの戦略（ローリングアップデート・ロールバック・ブルー／グリーン・カナリア）](03-deploy-strategies.md) — Deployment のローリングアップデートと maxSurge／maxUnavailable・rollout の操作とロールバック・失敗した更新の見分け方・ラベルと Service だけで作るブルー／グリーンとカナリア
- [Helm と Kustomize（既存パッケージのデプロイと、環境ごとの差分の重ね方）](04-helm-kustomize.md) — Helm のチャート・リリース・リポジトリ・values・install／upgrade／rollback／uninstall・template と lint・Kustomize の base と overlay・images／replicas／patches／generators・Helm との使い分け
- [API の廃止・プローブ・kubectl による監視・コンテナーのログ](05-observe.md) — API の非推奨と廃止の規則・古い apiVersion の直し方・liveness／readiness／startup プローブの書き方と既定値・kubectl get／describe／events／top・コンテナーのログの読み方
- [Kubernetes でのデバッグ（Pod の状態の読み方・exec／port-forward／debug・よくある障害の直し方）](06-debug.md) — apply が失敗したときの読み方・Pod の STATUS と原因・describe と logs と events の順序・exec／cp／port-forward・エフェメラルコンテナーと Pod の複製・Deployment と Job の障害・設定と権限の障害
- [リソース要求と制限（requests・limits・QoS・LimitRange・ResourceQuota）](07-resources.md) — CPU とメモリの単位・requests と limits の効き方・QoS クラス・kubectl set resources・LimitRange の既定値と範囲・ResourceQuota の合計と個数・拒否されたときの読み方
- [ConfigMap と Secret（作り方・環境変数とファイルでの使い方・更新の反映・Downward API）](08-config.md) — ConfigMap と Secret の作成コマンドと YAML・環境変数／ファイル／コマンド引数としての利用・更新が反映される条件・Secret の型と取り扱い・Downward API・よくある障害
- [認証・認可・アドミッション制御と ServiceAccount、CRD とオペレーターの利用](09-access-extend.md) — API サーバーのリクエストの3段階・認証の方式と 401／403・RBAC の最小の作り方と確認・アドミッション制御（変更用と検証用・既定のプラグイン）・ServiceAccount の作成と Pod での使い方・CRD とカスタムリソースを使う・オペレーターの入れ方
- [アプリケーションのセキュリティ（SecurityContext・Capabilities・seccomp・Pod Security Admission）](10-security-context.md) — Pod と コンテナーの securityContext の項目と優先順位・runAsUser／runAsNonRoot／fsGroup／readOnlyRootFilesystem／allowPrivilegeEscalation・Linux capabilities の add と drop・seccomp・Pod Security Standards と Pod Security Admission・restricted に通る書き方・確認のコマンド
- [Service と Ingress（アプリへのアクセスの提供と、つながらないときの切り分け）](11-services-ingress.md) — Service の selector と port と targetPort・ClusterIP／NodePort／LoadBalancer／ExternalName／ヘッドレス・kubectl expose と create service・EndpointSlice と DNS の名前・つながらないときの順序・Ingress のルールと pathType と TLS・kubectl create ingress
- [NetworkPolicy（通信の許可ルールの書き方と確認）](12-networkpolicy.md) — NetworkPolicy の隔離の規則・全拒否と許可の書き方・podSelector と namespaceSelector の OR と AND・ports と endPort と ipBlock・DNS の egress・よくある課題の型（フロント→API→DB）・確認の手順

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
