"""想定内のエラーを表す例外クラス。"""


# 🔵 Intent: FR-026 想定内エラーの基底。main() で捕捉し、stderr に出して非0を返す。
#    🟡 名前が Test で始まり pytest が収集候補にして警告を出すため、
#    __test__ = False で除外する。
class TestcaseGeneratorError(Exception):
    """想定内のエラーの基底クラス。"""

    __test__ = False


# 🔵 Intent: FR-102 仕様メモを読めないときの例外。
# 🟡 メッセージは呼び出し側で組み立てず、ここで固定して文言を一か所にまとめる。
class SpecReadError(TestcaseGeneratorError):
    """仕様メモを読み込めないことを表す。"""

    def __init__(self, path: str) -> None:
        super().__init__(f"仕様メモを読み込めません: {path}")
