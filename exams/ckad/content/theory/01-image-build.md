---
title: コンテナーイメージの定義・ビルド・変更（Containerfile・マルチステージ・タグ・save と load）
order: 1
field: アプリケーションの設計とビルド
desc: イメージとレイヤー・Dockerfile と Containerfile の命令・ENTRYPOINT と CMD と Kubernetes の command／args・podman／docker の build・マルチステージ・タグとダイジェスト・save／load・既存イメージの変更・Kubernetes で使うときの設定
---

# コンテナーイメージの定義・ビルド・変更

「アプリケーションの設計とビルド」は公式カリキュラムで **20%**。本章は最初の項目に対応する。対象は Kubernetes v1.37。

| カリキュラムの項目（原文の言い換え） | 節 |
| --- | --- |
| コンテナーイメージを定義し、ビルドし、変更する | 1〜9 |
| 適切なワークロードリソースを選んで使う | 次章（02-workload-design） |
| マルチコンテナー Pod の設計パターンを理解する | 次章（02-workload-design） |
| 永続ボリュームと一時ボリュームを使う | 次章（02-workload-design） |

この章の実技は **端末でイメージを作って、タグを付け、tar に保存し、必要ならもう一度読み込む**ところまで。ビルドのコマンドは **podman でも docker でも同じ綴り**（`build` `tag` `save` `load` `run` `images` `rmi`）なので、以下は podman で書く。docker に読み替えるときは `podman` を `docker` にするだけ。
〔補足：試験環境にどちらのツールが入っているかは公開資料で確認できていない。入っている方を使う〕

---

## 1. 用語の整理

- **イメージ**：アプリと依存物をまとめた、読み取り専用の部品。**レイヤー**（ファイルシステムの差分）を積み重ね、設定（起動コマンド・環境変数・ユーザーなど）を持つ。
- **コンテナー**：イメージから起動した実行中のプロセス。
- **レジストリ**：イメージの置き場所（Docker Hub・`registry.k8s.io`・社内のものなど）。
- **名前の形**：`[レジストリ[:ポート]/][名前空間/]名前[:タグ][@ダイジェスト]`。例：`docker.io/library/nginx:1.27`、`registry.example.com:5000/team/app:1.2`。
- **Dockerfile と Containerfile は同じ形式**。podman は `Containerfile` の名前も使う。

---

## 2. 命令の早見表

| 命令 | 意味 | 覚えること |
| --- | --- | --- |
| `FROM` | 元にするイメージ。ステージの始まり | `FROM x AS name` でステージに名前を付ける。ファイルの最初の命令（`ARG` だけは前に置ける） |
| `RUN` | ビルド中にコマンドを実行し、結果をレイヤーにする | 関連するコマンドは `&&` で1つにまとめるとレイヤーが減る |
| `COPY` | ビルドの文脈（ディレクトリ）からファイルを入れる | `COPY --from=<ステージ>` で別のステージから入れる |
| `ADD` | `COPY` に加えて、URL と tar の展開ができる | 通常は `COPY` を使う |
| `WORKDIR` | 以降の命令の作業ディレクトリ | 無ければ作られる |
| `ENV` | 環境変数。**実行時にも残る** | |
| `ARG` | ビルド時だけの変数（`--build-arg` で渡す） | 実行時の環境には残らない |
| `EXPOSE` | 待ち受けるポートの**記録**（公開はしない） | ドキュメントの役割。ポートは開かれない |
| `USER` | 以降（と実行時）のユーザー | Kubernetes の `runAsNonRoot` と組み合わせるなら **UID を数字で**書く |
| `ENTRYPOINT` | 起動するプログラム | `docker run` の引数では置き換わらない（`--entrypoint` で上書き） |
| `CMD` | 既定の引数（または既定のコマンド） | 起動時の引数で置き換わる |
| `LABEL` | メタデータ | |
| `HEALTHCHECK` | コンテナー単体のヘルスチェック | podman の既定のイメージ形式（oci）では**無視される**（下記）。Kubernetes では使われない（プローブを使う） |

### ENTRYPOINT と CMD

起動時の命令は **ENTRYPOINT ＋ CMD** をつなげたもの。ENTRYPOINT は「何を動かすか」、CMD は「既定の引数」。

```dockerfile
ENTRYPOINT ["/app/run.sh"]
CMD ["world"]
```

```bash
podman run --rm app:1.0              # /app/run.sh world
podman run --rm app:1.0 there        # /app/run.sh there      （CMD が置き換わる）
podman run --rm --entrypoint echo app:1.0 hi    # echo hi     （ENTRYPOINT を上書き）
```

- **exec 形式**（`["実行ファイル", "引数"]`、JSON なのでダブルクォート）と、**shell 形式**（`CMD echo hi`）がある。shell 形式は `/bin/sh -c` を経由して起動する。**ENTRYPOINT は exec 形式にする**のが定石（shell 形式の ENTRYPOINT は CMD と起動時の引数を無視する）。
- exec 形式は**シェルを通さない**ので、`$HOME` のような変数は展開されない。変数を使うなら `["sh", "-c", "echo $HOME"]` と書く。
- 派生イメージで `ENTRYPOINT` を書くと、元のイメージの `CMD` は**空に戻る**。

**Kubernetes との対応**：Pod の `command` が **ENTRYPOINT** を、`args` が **CMD** を置き換える。

| Pod に書いたもの | 実行されるもの |
| --- | --- |
| 何も書かない | イメージの ENTRYPOINT ＋ CMD |
| `args` だけ | イメージの ENTRYPOINT ＋ `args` |
| `command` だけ | `command` だけ（イメージの CMD は使われない）〔補足：公式の説明は command と args の個別の説明のみ。この組み合わせは containerd などのランタイムの動作〕 |
| `command` ＋ `args` | `command` ＋ `args` |

---

## 3. 最小の Containerfile を作ってビルドする

```bash
mkdir app && cd app
cat > run.sh <<'EOF'
#!/bin/sh
echo "$GREETING $1"
EOF
cat > Containerfile <<'EOF'
FROM docker.io/library/busybox:1.37
WORKDIR /app
ENV GREETING=hello
COPY run.sh /app/run.sh
RUN chmod +x /app/run.sh
USER 1000
ENTRYPOINT ["/app/run.sh"]
CMD ["world"]
EOF

podman build -t app:1.0 .           # 最後の「.」がビルドの文脈（COPY の元）
podman images                        # localhost/app  1.0
podman run --rm app:1.0              # hello world
```

実機（podman 5.7）で確認した動作：

- **`-f` を省略すると、カレントに `Containerfile` があればそれを、無ければ `Dockerfile` を使う**（両方あれば `Containerfile`）。別の名前は `-f Dockerfile.prod` で指定する。docker の既定は `PATH/Dockerfile`（docker は `Containerfile` を探さない〔補足：docker 側の挙動は公式リファレンスの記述で確認。手元には docker が無い〕）。
- ローカルでビルドしたイメージの名前には **`localhost/` が付く**（`app:1.0` → `localhost/app:1.0`）。Kubernetes から参照するときの名前は、この完全な形になる場合がある（8 節）。
- **`HEALTHCHECK` を書いても、podman の既定の `--format oci` では無視される**（`HEALTHCHECK is not supported for OCI image format and will be ignored` の警告）。`--format docker` を付けると保存される。

ビルドの主なオプション：

| オプション | 意味 |
| --- | --- |
| `-t 名前:タグ` | 名前を付ける（複数回書ける） |
| `-f ファイル` | Containerfile／Dockerfile のパス |
| `--build-arg KEY=値` | `ARG` に値を渡す |
| `--target ステージ` | そのステージまででビルドを止める（5 節） |
| `--no-cache` | レイヤーのキャッシュを使わない |
| `--format docker` | docker 形式で作る（`HEALTHCHECK` を残したいとき） |

### ビルドの文脈と除外

`podman build .` は **「.」の中身をすべてビルドの文脈として渡す**。`COPY . /src` はそれを全部入れる。入れたくないファイル（`.git`・秘密・ビルド成果物）は **`.dockerignore`（または `.containerignore`）** に書いて除外する。実機で、`secret.txt` を `.dockerignore` に書いて `COPY . /src` すると `/src` に入らないことを確認した。podman は `.containerignore` も読み、**両方あるときは `.containerignore` だけを使う**（podman 5.7 で、`.dockerignore` と `.containerignore` に別のファイルを書いて確認した）。docker は `.dockerignore` だけを読む（https://docs.docker.com/build/concepts/context/）。`.gitignore` はビルドの文脈では読まれない。

### キャッシュを効かせる順序

命令は上から順にレイヤーになり、**ある命令が変わると、それ以降のキャッシュは使えない**。変わりにくいものを上に、変わりやすいものを下に置く。

```dockerfile
COPY requirements.txt .          # 依存の定義だけを先にコピー
RUN pip install -r requirements.txt
COPY . .                         # ソースは最後。ソースを直しても上のレイヤーは再利用される
```

---

## 4. 動かして確かめる・中を見る

```bash
podman run --rm app:1.0 there                       # 引数を変えて起動
podman run --rm -it --entrypoint sh app:1.0         # 中に入る（ENTRYPOINT を sh に）
podman inspect app:1.0 --format '{{.Config.Entrypoint}} {{.Config.Cmd}} {{.Config.User}}'
podman history app:1.0                              # レイヤーと、それを作った命令・サイズ
podman images                                       # 一覧とサイズ
podman rmi app:1.0                                  # イメージを消す
```

- `podman inspect` の `.Config` が、ENTRYPOINT・CMD・User・Env・Labels・ExposedPorts を持つ。
- `podman ps -a` で止まったコンテナーも見る。`podman rm` で消す。

---

## 5. マルチステージビルド

ビルド用の道具（コンパイラーなど）を最終イメージに残さないための書き方。`FROM` を複数書き、**最後のステージだけが最終イメージ**になる。前のステージから必要なものだけ `COPY --from=` で持ってくる。

```dockerfile
FROM docker.io/library/golang:1.26 AS build
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 go build -o /out/app .

FROM docker.io/library/busybox:1.37
COPY --from=build /out/app /usr/local/bin/app
USER 1000
ENTRYPOINT ["app"]
```

（実機では、Go の代わりに busybox でファイルを作る形で確認した：ビルド用ステージ込みのイメージ 25.6 MB に対し、最終イメージは 4.67 MB。`--target build` はその最初のステージで止まる。）

```bash
podman build -t app:multi .                   # 最後のステージ（最終イメージ）
podman build --target build -t app:build .    # 名前を付けたステージで止める（デバッグ用）
```

- ステージには `AS 名前` を付ける。付けなければ `--from=0`（0 始まりの番号）でも参照できる。
- 最終イメージには**最後のステージの内容だけ**が入る。途中のステージは最終イメージに残らない。
- 最終ステージの元は用途で選ぶ：`scratch`（空。静的なバイナリ向け）・`busybox`・`alpine`・`*-slim`。小さいほど配布が速く、攻撃面も小さい。

---

## 6. 既存のイメージを変更する

| 方法 | コマンド | 特徴 |
| --- | --- | --- |
| **Containerfile で派生**（推奨） | `FROM 元イメージ` ＋ 追加の命令 → `build` | 手順が残り、再現できる |
| コンテナーから commit | `podman commit コンテナー 新しい名前:タグ` | 手作業の変更をそのままイメージにする。手順が残らない |

```bash
# 派生：元の busybox に設定ファイルを足す
cat > Containerfile <<'EOF'
FROM app:1.0
COPY extra.conf /app/extra.conf
ENV GREETING=hi
EOF
podman build -t app:1.1 .

# commit：動いているコンテナーを変更して、そのままイメージにする
podman run -d --name tmp app:1.0 sleep 600
podman exec tmp sh -c 'echo extra > /extra.txt'
podman commit tmp app:1.2
podman rm -f tmp
podman run --rm app:1.2 cat /extra.txt      # extra
```

- **イメージ自体は変更できない**（読み取り専用）。変更とは「新しいイメージを作る」こと。
- 設定（ENV・CMD など）だけを変えるなら、派生で `ENV`・`CMD` を書き直すか、Kubernetes の `env`・`command`・`args` で上書きする。イメージを作り直さなくて済む。

---

## 7. タグとダイジェスト

```bash
podman tag app:1.0 app:latest                      # 同じイメージに別名（IMAGE ID は同じ）
podman tag app:1.0 registry.example.com/team/app:1.0    # 登録先を含む名前を付ける
podman push registry.example.com/team/app:1.0      # レジストリへ送る
podman pull docker.io/library/busybox:1.37
```

- **タグは付け替えられる**（`latest` や `1.0` が別のイメージを指すことがある）。**ダイジェスト**（`@sha256:…`）はイメージの内容のハッシュで、**変わらない**。
- タグを省くと **`latest`** になる。実運用では `latest` を避け、意味のあるタグ（`v1.42.0` など）か、ダイジェストで固定する。
- Kubernetes の `imagePullPolicy` の**既定値は、タグで決まる**：

| イメージの指定 | 省略したときの `imagePullPolicy` |
| --- | --- |
| タグなし | `Always` |
| `:latest` | `Always` |
| `:1.27` など `latest` 以外のタグ | `IfNotPresent` |
| ダイジェスト指定 | `IfNotPresent` |

  この既定は**オブジェクトを作ったときに決まり、あとでタグを変えても自動では変わらない**。

---

## 8. イメージをファイルにする：save と load

レジストリを使わずにイメージを運ぶとき（ノードへ持ち込む・提出用に保存する）の手順。

```bash
podman save -o app.tar app:1.0              # イメージをアーカイブにする（-o で出力先）
podman save --format oci-archive -o app-oci.tar app:1.0     # OCI 形式にしたいとき
podman load -i app.tar                      # アーカイブからイメージを戻す
# docker では:  docker save -o app.tar app:1.0  /  docker load -i app.tar
```

実機で確認した動作：

- `podman save` の既定の形式は **`docker-archive`**。`--format oci-archive` で OCI 形式にもなる。
- `-o` を付けないと**標準出力へ出る**（リダイレクトが要る）。
- **save は指定した名前（タグ）だけを保存する**。`app:1.0` を保存してから `app:1.0` と `app:latest` を消し、`load` すると、戻るのは **`app:1.0` だけ**（`latest` は戻らない）。
- `load` した名前を表示する（`Loaded image: localhost/app:1.0`）。

| コマンド | 対象 | 保持するもの |
| --- | --- | --- |
| `save` ／ `load` | **イメージ** | レイヤー・タグ・設定（ENTRYPOINT など）が残る |
| `export` ／ `import` | **コンテナーのファイルシステム** | 1つのレイヤーにまとめる。ENTRYPOINT や ENV などの設定は残らない |

**Kubernetes のノードにイメージを持ち込む**（レジストリが無いとき）には、ノードのコンテナーランタイムに取り込む必要がある。tar を作っただけでは Pod は使えない。取り込みはランタイムによって違う（containerd なら `ctr -n k8s.io images import`、など）〔補足：ノードへの取り込みの具体的な手順は環境次第で、公式ドキュメントには一般的な手順の記載が無い〕。そのときの注意：

- Pod の `image` は、取り込まれた**名前と完全に一致**させる（`localhost/app:1.0` として入ったなら、`image: localhost/app:1.0`）。
- `imagePullPolicy: Never`（または `IfNotPresent`）にして、レジストリへ取りに行かせない（`:latest` や タグ無しは既定で `Always` になり、取りに行って失敗する）。

---

## 9. Kubernetes でイメージを使う

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
spec:
  containers:
  - name: app
    image: registry.example.com/team/app:1.0      # 名前:タグ（またはダイジェスト）
    imagePullPolicy: IfNotPresent                  # Always / IfNotPresent / Never
    command: ["/app/run.sh"]                       # ENTRYPOINT を置き換える（任意）
    args: ["there"]                                # CMD を置き換える（任意）
    ports:
    - containerPort: 8080                          # 情報の記載（EXPOSE と同じ性質）
  imagePullSecrets:
  - name: regcred                                  # プライベートなレジストリの認証
```

```bash
# プライベートなレジストリの認証情報（Secret）を作る
kubectl create secret docker-registry regcred \
  --docker-server=registry.example.com --docker-username=u --docker-password=p
# Pod ではなく ServiceAccount に付けると、その ServiceAccount を使う全 Pod に効く
kubectl patch serviceaccount default -p '{"imagePullSecrets":[{"name":"regcred"}]}'

kubectl run app --image=busybox:1.37 --image-pull-policy=IfNotPresent -- sleep 3600   # コマンドで作る
kubectl set image deployment/web web=nginx:1.27.3        # 実行中の Deployment のイメージを変える
```

- **`kubectl run` の `--` 以降は、既定では `args`**（イメージの ENTRYPOINT に渡る引数）になる。**`command` にしたいときは `--command` を付ける**（`kubectl run app --image=busybox:1.37 --command -- sleep 3600`）。busybox のように ENTRYPOINT を持たないイメージでは、`args` が CMD を置き換えるので `sleep 3600` がそのまま動く。ENTRYPOINT を持つイメージ（例：専用のアプリ）では `args` はその引数になり、意図とずれやすい。`kubectl create job`・`cronjob` の `--` 以降は `command` になる。
- `imagePullSecrets` の Secret は、**Pod と同じ名前空間**にあること。型は `kubernetes.io/dockerconfigjson`（`docker-registry` で作ると自動でこの型）。
- 取得に失敗すると `ErrImagePull` → `ImagePullBackOff`（再試行の間隔は延びて、上限 5 分）。`kubectl describe pod` の Events に理由（名前の誤り・タグが無い・認証が無い）が出る。
- コンテナー内のユーザー：イメージの `USER` が root（0）で、Pod の `securityContext` に `runAsNonRoot: true` があると、起動が拒否される。**`USER` が数字でない（`USER app` のような名前）と、kubelet は root かどうか判定できず、起動を拒否する**〔補足：この挙動は kubelet のソースで知られているが、公式ドキュメントの本文には記載を確認できなかった〕。イメージには `USER 1000` のように数字で書くのが安全。

---

## 10. 典型的なミスと対処

| 症状・ミス | 原因と対処 |
| --- | --- |
| `COPY failed: file not found` | 文脈の外のファイル（`../x`）は入れられない。`.dockerignore` で除外していないかも確認 |
| ビルドのたびに依存を取り直して遅い | `COPY . .` を `RUN` で依存を入れる前に置いている。依存の定義だけを先にコピーする |
| `CMD echo $HOME` で変数が展開されない（exec 形式） | シェルを通さない。`CMD ["sh", "-c", "echo $HOME"]` にする |
| 引数を渡しても無視される | ENTRYPOINT が shell 形式（引数を無視する）。exec 形式にする |
| ビルドした `app:1.0` を Pod が見つけられない | ノードに取り込まれていない、または名前が違う（`localhost/app:1.0`）。`imagePullPolicy` が `Always` になっていないかも確認 |
| `latest` を指定したのに更新されない／別の版が動く | `latest` はタグの付け替えで中身が変わる。タグを固定する。`imagePullPolicy` は作成時に決まっていて、後からタグを変えても変わらない |
| `HEALTHCHECK` が効かない | podman の oci 形式では無視される。Kubernetes ではそもそも使われないので、プローブ（5 章）を書く |
| 秘密（パスワード・鍵）を `ENV` や `COPY` で入れた | レイヤーに残り、`history` や tar から読める。実行時に Secret で渡す |

---

## 11. まとめ：よく混同する点

| 比べるもの | 違い |
| --- | --- |
| Dockerfile と Containerfile | 同じ形式。podman は両方の名前を読む（`Containerfile` が優先）。docker の既定は `Dockerfile` |
| ENTRYPOINT と CMD | 何を動かすか／既定の引数。起動時の引数は CMD を置き換える |
| Pod の `command` と `args` | それぞれ ENTRYPOINT と CMD を置き換える |
| `ENV` と `ARG` | 実行時にも残る／ビルド時だけ |
| `EXPOSE` と `-p`（`ports`） | 記録だけ／実際に公開する（Kubernetes では `containerPort` も記録で、公開は Service） |
| `COPY` と `ADD` | `ADD` は URL と tar の展開もできる。通常は `COPY` |
| `save`／`load` と `export`／`import` | イメージ（レイヤー・設定が残る）／コンテナーのファイルシステム（設定は残らない） |
| タグとダイジェスト | 付け替えられる名前／内容のハッシュ（不変） |
| 派生ビルドと `commit` | 手順が残る／手作業の結果をそのまま保存 |
| マルチステージの途中のステージと最終ステージ | 最終イメージに入るのは最後のステージだけ |

---

## 12. 事実 → URL（v1.37）

| 事実 | URL |
| --- | --- |
| Dockerfile の命令（`FROM`・`RUN`・`COPY`・`ENV`・`ARG`・`EXPOSE`・`USER`・`ENTRYPOINT`・`CMD`・`HEALTHCHECK`）・exec 形式と shell 形式・`ENTRYPOINT` と `CMD` の組み合わせ表・`ENTRYPOINT` を書くと元の `CMD` が空になる・`EXPOSE` はポートを公開しない | https://docs.docker.com/reference/dockerfile/ |
| マルチステージ（`AS`・`COPY --from`・`--target`） | https://docs.docker.com/build/building/multi-stage/ |
| docker の `-f` の既定は `PATH/Dockerfile` | https://docs.docker.com/reference/cli/docker/image/build/ |
| `docker save -o`・`docker load -i` | https://docs.docker.com/reference/cli/docker/image/save/ ・ https://docs.docker.com/reference/cli/docker/image/load/ |
| podman の `build`（`Containerfile` 優先・`.containerignore`／`.dockerignore`・`--format`・`--target`）・`save`（既定は docker-archive）・`load`・`export`／`import` | https://docs.podman.io/en/latest/markdown/podman-build.1.html ・ https://docs.podman.io/en/latest/markdown/podman-save.1.html ・ https://docs.podman.io/en/latest/markdown/podman-load.1.html ・ 手元の podman 5.7（rootless）で実行して確認 |
| イメージ名・タグ・ダイジェスト・`imagePullPolicy` の既定値・`ImagePullBackOff`（上限 5 分）・`imagePullSecrets` | https://kubernetes.io/docs/concepts/containers/images/ |
| `command` が ENTRYPOINT、`args` が CMD に対応・`args` だけなら既定のコマンドに新しい引数 | https://kubernetes.io/docs/tasks/inject-data-application/define-command-argument-container/ |
| `imagePullPolicy` の既定（`:latest` なら `Always`、それ以外は `IfNotPresent`）・`command`／`args` のフィールド説明 | v1.37.4 の OpenAPI 定義（`core.v1.Container`） |
| `imagePullSecrets` を ServiceAccount に付ける（`kubectl patch serviceaccount`） | https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/ |
| `kubectl create secret docker-registry`・`kubectl run --image-pull-policy`・`kubectl set image` の書式 | 手元の kubectl v1.37.4 の `--help` と `--dry-run=client` で確認 |

〔補足〕を付けた点（`command` だけのときの CMD の扱い・試験環境のツール・ノードへの取り込みの手順・非数値の `USER` と `runAsNonRoot`・docker 側の挙動）はカードにしない。
