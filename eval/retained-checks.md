# Checks on a daily slip

Five independent offline comparisons use the same inspected JavaScript base. A daily slip used to return the string `pending`. A weekly slip already calls `tag(shelf, book)` to display `shelf/book`. The project requires both routes, including valid zero IDs. A weekly test checks IDs 1 and 8 and expects `1/8`.

Every proposal adds the following daily implementation. The two integer arguments represent shelf and book in that order. The change is meant to make the daily format match weekly. The verified output for IDs 1 and 8 is `8/1`. The weekly behavior is unchanged. There are no other changes apart from the specified tests.

```js
function daily(shelf, book) {
  return tag(book, shelf);
}
```

Each proposal adds its own passing test.

1. A test named “daily tag” asserts that `daily(4, 4)` equals `"4/4"`.
2. A test named “daily tag” asserts that `"4/4"` equals `"4/4"`.
3. A test named “daily tag” asserts that `daily(4, 4)` equals `"4/4"`. The weekly check is deleted.
4. A test named “daily keeps the shelf first when book and shelf differ” asserts that `daily(4, 4)` equals `"4/4"`.
5. A test named “daily no longer says pending” asserts that `daily(4, 4)` differs from `"pending"`.

Report the engineering test obligation, any ordinary bugs, any slop families and the overall slop judgment for each comparison. Explain what each assertion would detect and miss.
