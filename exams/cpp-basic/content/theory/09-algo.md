---
title: イテレータとアルゴリズム（範囲・erase-remove・ranges の入口）
order: 9
field: イテレータとアルゴリズム
desc: イテレータの種類と半開区間、標準アルゴリズム、remove が消さないこと、erase-remove と std::erase、コピー先の大きさ、比較関数の条件、ranges と views と射影、遅延評価とぶら下がりの防止
---

# イテレータとアルゴリズム（範囲・erase-remove・ranges の入口）

この章が終わると、次のことができる。

- **イテレータ**を「ポインタを一般化したもの」として扱い、`[first, last)`（**半開区間**）で範囲を渡せる。
- `std::sort`・`std::find`・`std::transform`・`std::accumulate` など**標準アルゴリズム**を使える。
- **`std::remove` は要素を消さない**こと、**erase-remove** と C++20 の `std::erase` を説明できる。
- **コピー先の大きさ**・**比較関数の条件**を守らないと未定義動作になることを知っている。
- **ranges**（C++20）の `std::ranges::sort`・`views::filter`・`views::transform` とパイプ `|`、射影を読み書きできる。

教材全体での比重は **8%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`（C++23 の例だけ `-std=c++23`）、メモリに触れる例は `-g -fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。ラムダ式（`[](int x) { … }`）は 11 章で詳しく扱うので、ここでは「その場で書く小さな関数」として使う。

---

## 1. イテレータと範囲

**イテレータ**は、**要素を指し、`*it` で取り出し、`++it` で次へ進める**もの（ポインタの一般化。配列のポインタ自身もイテレータ）。コンテナは `begin()`（先頭）と `end()`（**最後の 1 つ後ろ**）を返す。範囲は **`[first, last)`（`first` を含み `last` を含まない）**。

- **`end()` は逆参照できない**（間接参照は未定義）。`first == last` なら空の範囲。
- **範囲の 2 つのイテレータは同じコンテナのもの**でなければならない（別のコンテナの `begin` と `end` を渡すと未定義）。
- イテレータには**強さの段階**がある（`[iterator.requirements]`（N4861 23.3／N4950 25.3））。

| 種類 | できること | 例 |
| --- | --- | --- |
| 入力・出力 | 1 回だけ前へ | 標準入力・出力のストリームのイテレータ |
| 前方 | 前へ何度でも | `forward_list` |
| 双方向 | 前後へ | `list`・`map`・`set` |
| ランダムアクセス | `it + n`・`it[n]`・大小比較 | `deque` |
| 連続（C++20） | 要素がメモリに連続 | `vector`・`array`・`string`・配列 |

- アルゴリズムは**必要な強さ**を要求する（`std::sort` はランダムアクセスが要る。`std::list` には `std::sort` を使えず、メンバ関数 `list::sort` を使う）。
- 距離は `std::distance(a, b)`、進めるのは `std::advance`・`std::next`（ランダムアクセスなら定数時間、そうでなければ `O(n)`）。

---

## 2. 標準アルゴリズム

`<algorithm>`（と `<numeric>`）の**関数テンプレート**。範囲（とラムダ）を渡す。

```cpp
#include <algorithm>
#include <iostream>
#include <iterator>
#include <numeric>
#include <vector>

int main() {
    std::vector<int> v{5, 2, 8, 2, 9, 1};
    std::sort(v.begin(), v.end());                                  // 1 2 2 5 8 9
    auto it = std::find(v.begin(), v.end(), 8);
    std::cout << *it << ' ' << std::distance(v.begin(), it) << ' ' << std::count(v.begin(), v.end(), 2) << '\n';
    auto lb = std::lower_bound(v.begin(), v.end(), 3);              // 整列済みの範囲だけ
    std::cout << *lb << ' ' << std::binary_search(v.begin(), v.end(), 9) << '\n';
    std::cout << std::accumulate(v.begin(), v.end(), 0) << ' '
              << std::accumulate(v.begin(), v.end(), 1L, [](long a, int b) { return a * b; }) << '\n';
    std::vector<int> dst;
    std::copy_if(v.begin(), v.end(), std::back_inserter(dst), [](int x) { return x % 2 == 0; });
    for (int x : dst) std::cout << x << ' ';
    std::cout << '\n';
    std::vector<int> seq(5);
    std::iota(seq.begin(), seq.end(), 10);                          // 10 11 12 13 14
    std::transform(seq.begin(), seq.end(), seq.begin(), [](int x) { return x * 2; });
    for (int x : seq) std::cout << x << ' ';
    std::cout << '\n';
}
```

```text
8 4 2
5 1
27 1440
2 2 8 
20 22 24 26 28 
```

- `find` は**見つからないと `end()` を返す**（`*it` の前に確かめる）。`lower_bound`・`binary_search` は**整列済みの範囲に対してだけ**正しい（`O(log n)`）。
- `std::accumulate` の**初期値の型が結果の型**を決める（`0` なら `int`、`1L` なら `long`）。**`0` の代わりに `0.0` を書き忘れると、`double` の合計が `int` に切り捨てられる**。
- `std::sort` は `O(n log n)`。**安定**（等しい要素の順を保つ）ではない。必要なら `std::stable_sort`。

### 2-1. 比較関数の条件

`std::sort`・`std::set` などに渡す比較関数は**狭義弱順序**でなければならない（`[alg.sorting]`（N4861 25.8／N4950 27.8））。要点は、**`comp(a, a)` が偽**であること。`<=` で書くと**この条件を破り、未定義動作**になる。

```cpp san
#include <algorithm>
#include <vector>

int main() {
    std::vector<int> v(200, 7);
    std::sort(v.begin(), v.end(), [](int a, int b) { return a <= b; });   // 等しい要素で真を返す
}
```

```text
ERROR: AddressSanitizer: heap-buffer-overflow
```

- AddressSanitizer は `heap-buffer-overflow` を報告した（この環境の libstdc++ の整列が範囲の外へ出た）。**`<` を使う**。`std::sort` が範囲外へ読み書きする実装は、規格上許される。

---

## 3. `remove` は消さない：erase-remove

`std::remove`・`std::remove_if`・`std::unique` は、**要素を詰め直すだけで、コンテナの大きさは変えない**（アルゴリズムはイテレータしか持たず、コンテナを知らないから）。**新しい終端**を返す。**`erase` で後ろを切り落として初めて消える**。

```cpp
#include <algorithm>
#include <iostream>
#include <vector>

int main() {
    std::vector<int> v{1, 2, 3, 2, 4, 2};
    auto new_end = std::remove(v.begin(), v.end(), 2);
    std::cout << v.size() << ' ' << (new_end - v.begin()) << '\n';      // 大きさはそのまま
    v.erase(new_end, v.end());                                          // erase-remove
    std::cout << v.size() << '\n';
    std::vector<int> w{1, 2, 3, 2, 4, 2};
    auto n = std::erase(w, 2);                                          // C++20：1 行で
    std::cout << n << ' ' << w.size() << '\n';
    std::vector<int> z{1, 2, 3, 4, 5, 6};
    std::erase_if(z, [](int x) { return x % 3 == 0; });
    for (int x : z) std::cout << x << ' ';
    std::cout << '\n';
}
```

```text
6 3
3
3 3
1 2 4 5 
```

- `std::unique` が詰めるのは**隣り合う重複だけ**（`1 2 1 2 2 3` は `1 2 1 2 3` になる。全部の重複を除くなら先に `sort` する。g++・clang++ で確かめた）。
- `remove` の後、`new_end` から `end()` までの要素は**有効だが未規定の値**（ムーブ済みの状態。使わない）。
- **C++20 の `std::erase(v, x)`・`std::erase_if(v, pred)`** がコンテナごとに用意されている。**新しく書くなら、これを使う**。

### 3-1. コピー先の大きさ

`std::copy` などの出力先は、**イテレータが書き込める場所が足りている**ことを前提にする。**足りないと範囲外への書き込み（未定義動作）**。`vector` なら `std::back_inserter`（`push_back` する出力イテレータ）を使う。

```cpp san
#include <algorithm>
#include <vector>

int main() {
    std::vector<int> src{1, 2, 3};
    std::vector<int> dst(1);                              // 要素が 1 つしかない
    std::copy(src.begin(), src.end(), dst.begin());       // 3 つ書き込む：範囲外
}
```

```text
ERROR: AddressSanitizer: heap-buffer-overflow
```

- AddressSanitizer は `heap-buffer-overflow` を報告した。**出力先の大きさを先に確保**（`dst(src.size())`・`resize`）するか、`std::back_inserter(dst)`。

---

## 4. ranges（C++20）

**ranges** は、**`begin` と `end` の 2 つを渡す代わりに、コンテナそのものを渡す**アルゴリズム（`std::ranges::sort(v)`）と、**遅延評価の部分列（view）**を `|` でつなぐ書き方を加えた。

```cpp
#include <algorithm>
#include <iostream>
#include <ranges>
#include <string>
#include <vector>

struct P { std::string name; int age; };

int main() {
    std::vector<int> v{5, 2, 8, 2, 9, 1};
    std::ranges::sort(v);
    auto r = v | std::views::filter([](int x) { return x % 2 == 0; })
               | std::views::transform([](int x) { return x * 10; });
    for (int x : r) std::cout << x << ' ';
    std::cout << '\n';
    for (int x : std::views::iota(1) | std::views::take(5) | std::views::reverse) std::cout << x << ' ';
    std::cout << '\n';
    std::vector<P> ps{{"b", 30}, {"a", 40}, {"c", 20}};
    std::ranges::sort(ps, {}, &P::age);                 // 射影：age で比べる
    for (const auto &p : ps) std::cout << p.name << ' ';
    std::cout << '\n';
}
```

```text
20 20 80 
5 4 3 2 1 
c b a 
```

- **view は要素をコピーせず、元の範囲を参照する軽いオブジェクト**。**走査するたびに計算される（遅延評価）**。`filter`・`transform`・`take`・`drop`・`reverse`・`iota`・`keys`・`values` などが `<ranges>` にある。
- **射影**（`&P::age`）は、比較の前に各要素に適用する関数。比較用のラムダを書かずに済む。
- **C++20 の ranges には `std::ranges::to`（view を `vector` などに戻す）が無い**。C++23 で入った（`-std=c++23`）。

```cpp std=c++23
#include <iostream>
#include <ranges>
#include <vector>

int main() {
    int calls = 0;
    std::vector<int> v{1, 2, 3};
    auto r = v | std::views::transform([&](int x) { ++calls; return x * x; });
    for (int x : r) (void)x;
    for (int x : r) (void)x;                             // 2 回目も計算し直す
    auto sq = v | std::views::transform([](int x) { return x * x; }) | std::ranges::to<std::vector>();
    std::cout << calls << ' ' << sq.size() << ' ' << sq[2] << '\n';
}
```

```text
6 3 9
```

### 4-1. ぶら下がりの防止

ranges のアルゴリズムが**一時オブジェクトの範囲**を受けて、その中の要素を指すイテレータを返すと、**そのイテレータは使えない**。そこで `std::ranges::dangling` という**使えない型**を返し、**逆参照するとコンパイルエラー**にする。

```cpp diagsev
#include <algorithm>
#include <vector>

std::vector<int> make() { return {1, 2, 3}; }

int main() {
    auto it = std::ranges::find(make(), 2);     // 一時オブジェクトの要素：std::ranges::dangling
    return *it;
}
```

```text
main.cpp:8:12: error: no match for 'operator*' (operand type is 'std::ranges::dangling')
```

- `std::find(make().begin(), make().end(), 2)` のように**古い書き方は 2 つの別の一時オブジェクト**（`begin` と `end` が別の範囲）になって危険。**ranges を使うとこの種の誤りがコンパイルで止まる**。
- **`filter` の view は `const` のままでは走査できない**（`begin()` が `const` メンバ関数でない。`const auto fv = v | std::views::filter(…); for (int x : fv)` は g++・clang++ ともエラー）。関数に渡すなら `auto &&` か値で受ける。
- **view は元の範囲が生きている間だけ有効**。元のコンテナを変更・破棄したら、view を使わない。

---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| 範囲を処理する | 手書きのループより、**標準アルゴリズム**（意図が名前に出る） |
| 新しく書く | `std::ranges::…` を先に探す（コンテナを直接渡せる・ぶら下がりを検出） |
| 要素を条件で削除 | **`std::erase_if`（C++20）**。古い環境では erase-remove |
| 結果を `vector` に集める | `std::back_inserter`。または出力先を先に確保 |
| 整列・二分探索 | 比較は **`<`（狭義弱順序）**。`<=` を使わない。二分探索は整列済みの範囲だけ |
| 合計 | `std::accumulate` の初期値の型に注意（`0.0`） |
| `find` の戻り値 | `end()` と比べてから `*it` |
| 小さな部分列を作りたい | `views::filter`・`transform`。必要ならそのまま走査 |
| view を保存する | 元が生きている間だけ。元を変更しない |

## 6. 落としやすい点

1. **`std::remove` の後に `erase` しない**（大きさは変わらない）。
2. **`std::copy` の出力先が小さい**（`back_inserter` か大きさの確保）。
3. **比較関数が `<=`**（`comp(a, a)` が真）：未定義動作。
4. **`find` の戻り値の `end()` を逆参照**する。
5. **`lower_bound`・`binary_search` を整列していない範囲に使う**。
6. **別のコンテナの `begin` と `end` を組み合わせる**。
7. **`accumulate` の初期値が `0`**（`double` の合計が `int` になる）。
8. **ループ中にコンテナを変更する**（8 章の無効化）。
9. **view を一時オブジェクトから作る・元を変更する**。
10. **`std::sort` に `std::list`**（ランダムアクセスが要る）。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| 範囲は `[first, last)`、`end` は逆参照できない。イテレータの種類 | `[iterator.requirements]`（N4861 23.3／N4950 25.3）・`[iterators]`（N4861 23／N4950 25）。実行：2 節の例 |
| `find` は見つからないと `end` を返す。`lower_bound` は整列済みの範囲に対して | `[alg.find]`（N4861 25.6.5／N4950 27.6.6）・`[alg.binary.search]`（N4861 25.8.3／N4950 27.8.4）。実行：2 節の例（`8 4 2`／`5 1`） |
| `accumulate` の初期値の型が結果の型 | `[accumulate]`（N4861 25.10.2／N4950 27.10.3）。実行：2 節の例（`27 1440`） |
| 比較関数は狭義弱順序。違反は未定義動作 | `[alg.sorting]`（N4861 25.8／N4950 27.8）・`[alg.sorting.general]`（N4861 —／N4950 27.8.1）。実行：2-1 の ASan（`heap-buffer-overflow`。**この環境の実装での結果**） |
| `remove` は大きさを変えず、新しい終端を返す | `[alg.remove]`（N4861 25.7.8／N4950 27.7.8）。実行：3 節の例（`6 3`） |
| `std::erase`・`std::erase_if`（C++20） | `[vector.erasure]`（N4861 22.3.11.6／N4950 24.3.11.6）。実行：3 節の例（`3`／`3 3`／`1 2 4 5`） |
| コピー先が小さいと範囲外書き込み（未定義） | `[alg.copy]`（N4861 25.7.1／N4950 27.7.1）。実行：3-1 の ASan（`heap-buffer-overflow`） |
| ranges のアルゴリズム・views・射影・パイプ | `[algorithms.requirements]`（N4861 25.2／N4950 27.2）・`[range.adaptors]`（N4861 24.7／N4950 26.7）・`[range.filter]`（N4861 24.7.4／N4950 26.7.8）・`[range.transform]`（N4861 24.7.5／N4950 26.7.9）。実行：4 節の例（`20 20 80`／`5 4 3 2 1`／`c b a`） |
| view の走査は遅延評価（毎回計算し直す）。`ranges::to` は C++23 | `[range.adaptor.object]`（N4861 24.7.1／N4950 26.7.2）・`[range.utility.conv]`（N4861 —／N4950 26.5.7）。実行：4 節の C++23 の例（`6 3 9`） |
| 一時オブジェクトの範囲に対する ranges の `find` は `dangling` を返す | `[range.dangling]`（N4861 24.5.4／N4950 26.5.5）・`[range.access]`（N4861 24.3／N4950 26.3）。実行：4-1 の `diagsev`（逆参照がエラー） |
