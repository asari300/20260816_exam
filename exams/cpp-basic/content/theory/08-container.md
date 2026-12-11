---
title: STL コンテナ（vector・string・array・map・unordered_map・set と無効化規則）
order: 8
field: STL コンテナ
desc: vector の容量と添字検査、イテレータ・参照・ポインタの無効化規則、string と string_view、array、map と unordered_map と set、operator[] が挿入する罠、範囲 for のコピー、計算量
---

# STL コンテナ（vector・string・array・map・unordered_map・set と無効化規則）

この章が終わると、次のことができる。

- `std::vector`・`std::string`・`std::array`・`std::map`・`std::unordered_map`・`std::set` を、**用途と計算量**で選べる。
- **イテレータ・参照・ポインタが無効になる条件**（再配置・`erase`・再ハッシュ）を言える。
- `[]` と `at()` の違い、`map` の `operator[]` が**要素を作る**ことを説明できる。
- `std::string_view` の**ぶら下がり**と、範囲 `for` の**コピー**を避けられる。

教材全体での比重は **10%**（教材独自の配分）。例は g++ 15.3.0 と clang++ 21.1.8（標準ライブラリはどちらも libstdc++ 15）、`-std=c++20 -Wall -Wextra -pedantic`、メモリに触れる例は `-g -fsanitize=address,undefined` も付けた。x86-64 Linux（LP64）。**容量の増え方・短い文字列の格納方法・検査の有無は処理系（libstdc++）の実装**で、規格が保証しない所には「この環境の結果」と書く。

---

## 1. `std::vector`

**連続した動的配列**。要素は連続して並び（`data()` で先頭のポインタが取れ、C の関数に渡せる）、**末尾への追加が平均して定数時間**。要素数 `size()` と**確保済みの容量** `capacity()` は別。容量を超えて追加すると、**新しい領域に確保し直して要素を移す（再配置）**。

```cpp
#include <iostream>
#include <vector>

int main() {
    std::vector<int> v;
    std::size_t last = 0;
    for (int i = 0; i < 20; i++) {
        v.push_back(i);
        if (v.capacity() != last) { last = v.capacity(); std::cout << last << ' '; }
    }
    std::cout << '\n';
    v.clear();
    std::cout << v.size() << ' ' << (v.capacity() >= 20) << '\n';
}
```

```text
1 2 4 8 16 32 
0 1
```


- 容量は 1・2・4・8・16・32 と倍々に増えた（**libstdc++ の実装**。倍率は規格が決めない。`[vector.capacity]`（N4861 22.3.11.3／N4950 24.3.11.3））。`clear()` は**要素を消し、libstdc++ では容量を減らさない**（規格は容量が減らないとは明記していない。手放したいなら `shrink_to_fit()`、ただし**非拘束の要求**）。
- **見込みの個数が分かるなら `reserve(n)`** で再配置を避ける。`push_back(x)` は `x` をコピー（右辺値ならムーブ）、`emplace_back(args…)` は**コンストラクタに引数を転送して、その場で作る**（7 章）。
- `std::vector<bool>` は**ビットを詰めた特殊な実装で、`operator[]` が代理オブジェクトを返す**（2 章）。`bool` の配列が欲しければ別の型（`std::vector<char>` など）を使う。

### 1-1. `[]` と `at()`

- `v[i]`：**範囲検査をしない**（範囲外は未定義動作）。
- `v.at(i)`：**範囲外なら `std::out_of_range` を投げる**（12 章）。

```cpp
#include <iostream>
#include <stdexcept>
#include <vector>

int main() {
    std::vector<int> v{1, 2, 3};
    try {
        v.at(5) = 0;
    } catch (const std::out_of_range &) {
        std::cout << "out_of_range\n";
    }
}
```

```text
out_of_range
```


`v[5]` は**未定義動作**（事前条件の違反）。**この環境の libstdc++ 15 は、最適化なし（`-O0`）のビルドでは `_GLIBCXX_ASSERTIONS` を自動で有効にし、範囲外の添字で `abort` する**。最適化を付けると検査は外れ、**何も報告せず進む**。

```cpp rc
#include <vector>

int main() {
    std::vector<int> v(3);
    v[5] = 1;                 // 範囲外：未定義動作
}
```

```text
[終了コード 134]
```


```cpp O2 warn
#include <iostream>
#include <vector>

int main() {
    std::vector<int> v(3);
    v[5] = 1;                 // 範囲外：未定義動作（-O2 のこの環境では検査されない）
    std::cout << "done\n";
}
```

```text
done
```


- 1 つ目（`-O0`）は `Assertion '__n < this->size()' failed.` を標準エラー出力に出して異常終了（終了コード 134 = SIGABRT）。2 つ目（`-O2`）は `done` を出して**普通に終わる**。**どちらも規格の保証ではない**。**未定義動作は、検査があるビルドで見つかるだけ**で、最適化ビルドで黙って壊れる。サニタイザ（12 章）と `-D_GLIBCXX_ASSERTIONS` で検査を保つ。

---

## 2. イテレータ・参照・ポインタの無効化

要素を指す**イテレータ・参照・ポインタ**は、コンテナを変更すると**使えなくなる**（無効化）ことがある。無効になったものを使うと**未定義動作**。規則はコンテナごとに違う（`[container.requirements.general]`（N4861 22.2.1／N4950 24.2.2.1）・`[vector.modifiers]`（N4861 22.3.11.5／N4950 24.3.11.5））。

| コンテナ | 追加で | 削除で |
| --- | --- | --- |
| `vector` | **再配置が起きれば全部**無効。起きなければ追加位置**以降**が無効 | 削除位置**以降**が無効 |
| `deque` | 両端への追加で**イテレータは**無効（**参照・ポインタは有効**）。途中への挿入は全部無効 | 両端以外の削除は全部無効 |
| `list`・`forward_list` | **どれも無効にならない** | 削除した要素**だけ**無効 |
| `map`・`set`（順序つき） | **どれも無効にならない** | 削除した要素**だけ**無効 |
| `unordered_map`・`unordered_set` | **再ハッシュが起きればイテレータが無効**（**参照・ポインタは有効**） | 削除した要素**だけ**無効 |

- `std::string` は、`[]`・`at`・`front`・`back`・`begin`・`end` など**一部を除く非 `const` のメンバ関数で、イテレータ・参照・ポインタが無効になりうる**（`[string.require]`（N4861 21.3.2.1／N4950 23.4.3.2））。**変更したら取り直す**。
```cpp san
#include <vector>

int main() {
    std::vector<int> v(3);
    int &r = v[0];
    if (v.size() == v.capacity()) v.push_back(4);   // 容量が足りないので再配置される
    r = 10;                                         // 古い領域への書き込み：ぶら下がり参照
}
```

```text
ERROR: AddressSanitizer: heap-use-after-free
```


- AddressSanitizer は `heap-use-after-free` を報告した。**`push_back` の後で、前に取った参照・イテレータ・`data()` のポインタを使わない**。
- **ループ中に `erase` してはいけない書き方**に注意：`erase` した後のイテレータは無効。**`erase` の戻り値（次の要素のイテレータ）で更新する**。

```cpp
#include <iostream>
#include <vector>

int main() {
    std::vector<int> v{1, 2, 3, 2, 4};
    for (auto it = v.begin(); it != v.end();) {
        if (*it == 2) it = v.erase(it);      // erase は次の要素のイテレータを返す
        else ++it;
    }
    for (int x : v) std::cout << x << ' ';
    std::cout << '\n';
    for (auto x : v) { x *= 2; std::cout << x << ' '; }   // コピーを変更している
    for (int x : v) std::cout << x << ' ';                // v は変わらない
    for (auto &x : v) x += 1;                              // 参照：v が変わる
    for (int x : v) std::cout << x << ' ';
    std::cout << '\n';
}
```

```text
1 3 4 
2 6 8 1 3 4 2 4 5 
```


- **範囲 `for` の `auto x` は要素のコピー**（変更しても元に影響しない。大きな型ではコピーの費用がかかる）。変更するなら `auto &`、読むだけなら `const auto &`。**範囲 `for` の中で、そのコンテナに追加・削除しない**（イテレータが無効になる）。
- **範囲 `for` の範囲式に関数の戻り値（一時オブジェクト）のメンバを渡す**（`for (const auto &s : make().items())`。`items()` は `make()` が返す一時オブジェクトの中身への参照を返す）と、C++20 までは**一時オブジェクトが `for` の本体の前に消えてぶら下がる**（g++・clang++ とも `-std=c++20` で ASan が `stack-use-after-scope` を報告）。**C++23 からは、範囲式の中の一時オブジェクトもループの間は延命される**（`-std=c++23` では g++ 15・clang++ 21 とも正常に動いた。`[stmt.ranged]`（N4861 8.6.4／N4950 8.6.5））。
- 削除の定石（`erase`-`remove`・C++20 の `std::erase_if`）は 9 章。

---

## 3. `std::string` と `std::string_view`

`std::string` は**文字の動的配列**（C の `char *` と違い、長さを持ち、必要なら自分でメモリを増やす）。**短い文字列はオブジェクトの内部に置く**実装（SSO）が一般的（規格は定めない）。

```cpp diagsev
#include <string>
int main() { std::string s = "a" + "b"; return s.size(); }
```

```text
main.cpp:2:34: error: invalid operands of types 'const char [2]' and 'const char [2]' to binary 'operator+'
```


```cpp warn
#include <iostream>
#include <string>

int main() {
    std::string s = "hello world";
    std::size_t p = s.find("xyz");
    std::cout << (p == std::string::npos) << ' ' << s.substr(6) << ' ' << s.starts_with("hello") << ' ' << s.find('o') << '\n';
    std::cout << static_cast<long>(p) << ' ' << (p < 0) << '\n';
}
```

```text
1 world 1 4
-1 0
```


- `"a" + "b"` は**ポインタどうしの足し算**でエラー（どちらかを `std::string` にする）。
- **`find` は見つからないと `std::string::npos`（符号なしの最大値）を返す**。`p < 0` は**常に偽**（g++ が警告した）。`p == std::string::npos` と比べる。`starts_with` は C++20、`contains` は C++23。
- `c_str()` は C の関数に渡すための終端つきのポインタ。**文字列を変更・破棄すると無効になる**。

**`std::string_view`**（C++17）は、**文字列の「覗き窓」**（先頭のポインタと長さだけ持ち、**所有しない**）。コピーなしで関数に渡せる。**元の文字列が破棄されるとぶら下がる**。

```cpp warn san
#include <iostream>
#include <string>
#include <string_view>

std::string make() { return "a string long enough to avoid the small buffer, yes"; }

int main() {
    std::string_view sv = make();      // 一時オブジェクトを指す：文の終わりで消える
    std::cout << sv.size() << '\n';
    std::cout << sv[0] << '\n';        // ぶら下がり
}
```

```text
ERROR: AddressSanitizer: heap-use-after-free
```


- AddressSanitizer は `heap-use-after-free` を報告した（長い文字列のため）。関数の引数に使うのは安全（呼び出しの間は元が生きている）が、**`string_view` を保存・返すときは元の寿命に注意**。

---

## 4. `std::array` と連想コンテナ

**`std::array<T, N>`** は大きさが**型の一部**の固定長配列。C の配列と違い、**ポインタに減衰せず、`==` で比べられ、`size()` が使える**。メモリの大きさは C の配列と同じ。

```cpp
#include <array>
#include <iostream>

int main() {
    std::array<int, 3> a{1, 2, 3}, b{1, 2, 3};
    std::cout << a.size() << ' ' << sizeof(a) << ' ' << (a == b) << ' ' << a.at(2) << '\n';
}
```

```text
3 12 1 3
```


連想コンテナは**キーで探す**。

| コンテナ | 並び | 探索（計算量） | キーの条件 |
| --- | --- | --- | --- |
| `std::map`／`std::set` | **キーの順**（通常は平衡木） | `O(log n)` | 順序比較（`<`） |
| `std::unordered_map`／`std::unordered_set` | **順序なし**（走査順は規格が決めず、実行環境で変わりうる） | 平均 `O(1)`・最悪 `O(n)` | ハッシュと `==` |
| `std::multimap`／`std::multiset` | キーの順（キーの重複可） | `O(log n)` | 同上 |

```cpp
#include <iostream>
#include <map>
#include <string>
#include <unordered_map>

int main() {
    std::map<std::string, int> counts;
    for (const char *w : {"b", "a", "b", "c", "b"}) counts[w]++;
    for (const auto &[k, v] : counts) std::cout << k << '=' << v << ' ';
    std::cout << '\n';
    std::cout << counts.size() << ' ';
    int n = counts["zzz"];                 // 存在しないキーの operator[] は挿入する
    std::cout << n << ' ' << counts.size() << ' ' << counts.contains("a") << ' ' << counts.contains("q") << '\n';
    counts.try_emplace("a", 100);          // 既にあれば何もしない
    counts.insert_or_assign("a", 7);       // あれば上書き
    std::cout << counts.at("a") << '\n';

    std::unordered_map<int, int> um;
    um[1] = 10;
    int &ref = um[1];
    for (int i = 2; i < 1000; i++) um[i] = i;       // 再ハッシュが起きる
    std::cout << (&ref == &um[1]) << ' ' << um.size() << '\n';
}
```

```text
a=1 b=3 c=1 
3 0 4 1 0
7
1 999
```


- **`map::operator[]` は、キーが無ければ値を既定構築して挿入する**（読むだけのつもりでも `size()` が増える）。**存在確認は `contains`（C++20）・`find`**、読み取りは `at`（無ければ `std::out_of_range`）。
- `operator[]` は `const` な `map` には使えない（挿入するかもしれないため）。
- `try_emplace`・`insert_or_assign`（C++17）は、「あれば何もしない」「あれば上書き」を**意図どおりに**書ける。
- `unordered_map` は**再ハッシュ**（要素が増えて）で**イテレータは無効**になるが、**要素への参照・ポインタは有効のまま**（上の `&ref == &um[1]` が 1）。
- `std::unordered_map` の**走査順に頼らない**（値の列を出力して比べるテストは壊れやすい）。

### 4-1. そのほかのコンテナ

| コンテナ | 用途 |
| --- | --- |
| `std::deque` | 両端の追加・削除が速い。要素は連続しない |
| `std::list` | 途中の挿入・削除でも他の要素が無効にならない。ただしキャッシュに不利で、ふつうは `vector` が速い |
| `std::stack`・`std::queue`・`std::priority_queue` | **アダプタ**（中身は `deque` や `vector`）。操作を絞った窓口 |

---

## 5. 判断の型

| 状況 | 判断 |
| --- | --- |
| 迷ったとき | **`std::vector`**（連続・キャッシュに有利・要素の追加が平均定数） |
| 個数が前もって分かる | `reserve` |
| 固定長 | `std::array` |
| キーで引く（順序が要る） | `std::map`／`std::set` |
| キーで引く（順序が要らない） | `std::unordered_map`／`std::unordered_set` |
| 読むだけの文字列引数 | `std::string_view`（保存しない）か `const std::string &` |
| 範囲外が起きうる添字 | `at()`（例外）。確実に範囲内なら `[]` |
| 存在確認 | `contains`／`find`。**`[]` で確認しない** |
| 要素を変更する範囲 `for` | `auto &`。読むだけなら `const auto &` |
| ループで削除する | `it = v.erase(it)`。または 9 章の `erase`-`remove`・`std::erase_if` |

## 6. 落としやすい点

1. **再配置で、前に取った参照・イテレータ・`data()` が無効になる**。
2. **`erase` の後のイテレータを使う**（戻り値で更新する）。
3. **`v[i]` は検査しない**。範囲外は未定義動作（最適化なしの libstdc++ では abort するが、保証ではない）。
4. **`map::operator[]` が要素を作る**（存在確認に使うと増える）。
5. **`string::find` の戻り値を `int`・`< 0` で比べる**（`npos` は符号なしの最大値）。
6. **`"a" + "b"` はポインタの足し算**。
7. **`std::string_view` の元が先に消える**。一時オブジェクトから作らない。
8. **`for (auto x : v)` はコピー**（変更が元に効かない）。
9. **ループ中にそのコンテナを変更する**。
10. **`unordered_map` の走査順を当てにする**。
11. **`std::vector<bool>` は `bool` の配列ではない**。

---

## 事実 → 根拠（規格の箇条・URL・実行）

| 事実 | 根拠 |
| --- | --- |
| `vector` の容量と再配置、`clear` は容量を減らさない。増え方は規格が決めない | `[vector.capacity]`（N4861 22.3.11.3／N4950 24.3.11.3）・`[vector.modifiers]`（N4861 22.3.11.5／N4950 24.3.11.5）。実行：1 節の例（`1 2 4 8 16 32`／`0 1`、**libstdc++ の結果**） |
| `at()` は範囲外で `out_of_range`、`[]` は検査しない（事前条件違反は未定義） | `[sequence.reqmts]`（N4861 22.2.3／N4950 24.2.4）・`[container.requirements.general]`（N4861 22.2.1／N4950 24.2.2.1）。実行：1-1 の例 |
| libstdc++ 15 は `-O0` で `_GLIBCXX_ASSERTIONS` を自動で有効にする。`-O2` では検査されない | libstdc++ のヘッダ `bits/c++config.h`（`! defined(__OPTIMIZE__)`）。実行：1-1 の 2 つの例（終了コード 134／`done`）。**規格の保証ではない** |
| 無効化規則（`vector`・`deque`・`list`・`map`・`unordered_map`） | `[vector.modifiers]`（N4861 22.3.11.5／N4950 24.3.11.5）・`[deque.modifiers]`（N4861 22.3.8.4／N4950 24.3.8.4）・`[associative.reqmts]`（N4861 22.2.6／N4950 24.2.7）・`[unord.req]`（N4861 22.2.7／N4950 24.2.8） |
| 再配置後の古い参照の使用は未定義 | 同上。実行：2 節の ASan（`heap-use-after-free`） |
| `erase` は次の要素のイテレータを返す。範囲 `for` の `auto x` はコピー | `[sequence.reqmts]`（N4861 22.2.3／N4950 24.2.4）・`[stmt.ranged]`（N4861 8.6.4／N4950 8.6.5）。実行：2 節の例（`1 3 4`／`2 6 8 1 3 4 2 4 5`） |
| `"a" + "b"` はポインタの加算でエラー。`find` は `npos`（符号なし）を返す | `[string.find]`（N4861 21.3.2.7.2／N4950 23.4.3.8.2）・`[expr.add]`（N4861／N4950 とも 7.6.6）。実行：3 節の `diagsev` と例（`-Wtype-limits` の警告、`-1 0`） |
| `string_view` は所有しない。元が消えるとぶら下がる | `[string.view]`（N4861 21.4／N4950 23.3）。実行：3 節の ASan（`heap-use-after-free`） |
| `map::operator[]` は存在しないキーを挿入する。`contains`（C++20）・`try_emplace`・`insert_or_assign`（C++17） | `[map.access]`（N4861 22.4.4.3／N4950 24.4.4.3）・`[associative.reqmts]`（N4861 22.2.6／N4950 24.2.7）。実行：4 節の例（`3 0 4 1 0`／`7`） |
| `unordered_map` の再ハッシュは参照・ポインタを無効にしない | `[unord.req]`（N4861 22.2.7／N4950 24.2.8）。実行：4 節の例（`1 999`） |
| `std::array` は大きさが型の一部、`==` で比べられる | `[array]`（N4861 22.3.7／N4950 24.3.7）。実行：4 節の例（`3 12 1 3`） |
