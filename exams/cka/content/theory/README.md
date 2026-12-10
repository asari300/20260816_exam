# Certified Kubernetes Administrator CKA 学習教材（Markdown版）

公式のシラバス（試験ガイド）に沿って作成した理論とオリジナル問題。

HTML版は `../../../../site/cka/index.html`、Ankiデッキは `../../../../dist/cka/` にある。

## 目次

- [公式集](00-formulas.md)
- [クラスターの構築と運用（kubeadm・アップグレード・etcd・HA）](01-cluster-setup.md) — コントロールプレーンとノードの構成要素・基盤の準備・kubeadm による構築・バージョンスキューとアップグレード・証明書・etcd のバックアップと復元・ノードの保守・HA コントロールプレーン
- [クラスターの構成（RBAC・Helm・Kustomize・拡張インターフェース・CRD とオペレーター）](02-cluster-config.md) — 認証と認可・Role と ClusterRole・RoleBinding・ServiceAccount・証明書でユーザーを作る手順・kubeconfig・Helm・Kustomize・CNI／CSI／CRI・CRD とオペレーター
- [ワークロード（Deployment・ローリングアップデート・ConfigMap と Secret・プローブ・オートスケール）](03-workloads.md) — Deployment と ReplicaSet・ローリングアップデートとロールバック・プローブ・StatefulSet／DaemonSet／Job／CronJob・ConfigMap と Secret・HPA とインプレースのリサイズ・サイドカー・PodDisruptionBudget
- [スケジューリングとリソース管理（requests/limits・アフィニティ・taint・優先度・静的 Pod）](04-scheduling.md) — requests と limits と QoS・LimitRange と ResourceQuota・nodeSelector とノードアフィニティ・Pod 間アフィニティ・taint と toleration・トポロジー分散・PriorityClass と preemption・静的 Pod・複数スケジューラー・Pod Security Admission
- [サービスとネットワーク（Pod 間の通信・Service・EndpointSlice・kube-proxy・CoreDNS）](05-services.md) — Kubernetes のネットワークモデル・Service の4種類（ClusterIP／NodePort／LoadBalancer／ExternalName）とヘッドレス・EndpointSlice・kube-proxy のモード・Pod と Service の DNS・CoreDNS の設定とデバッグ
- [外部公開とアクセス制御（Ingress・Gateway API・NetworkPolicy）](06-ingress-policy.md) — Ingress と IngressClass・Ingress コントローラー・Gateway API（GatewayClass／Gateway／HTTPRoute／ReferenceGrant）・Ingress との比較・NetworkPolicy の書き方と検証
- [ストレージ（ボリューム・PV と PVC・StorageClass と動的プロビジョニング）](07-storage.md) — ボリュームの種類・PersistentVolume と PersistentVolumeClaim・アクセスモード・回収ポリシー・StorageClass と動的プロビジョニング・ボリュームバインドモード・拡張・CSI
- [トラブルシューティング（クラスター・ノード・コントロールプレーン・ログと監視）](08-troubleshoot-cluster.md) — ノードとコントロールプレーンの障害の切り分け・kubelet と container runtime・静的 Pod のマニフェスト・証明書と kubeconfig・ノードの圧迫とエビクション・ログ・監視（metrics-server）
- [トラブルシューティング（アプリケーション・Pod・Service・ネットワーク）](09-troubleshoot-app.md) — Pod の状態別の切り分け・describe と logs と events・Deployment のロールアウト障害・Service と Endpoints と DNS の疎通確認・NetworkPolicy と Ingress の障害・kubectl debug と port-forward

## 出典

`../../sources/SOURCES.md` を参照。生成物は個人の学習用。
