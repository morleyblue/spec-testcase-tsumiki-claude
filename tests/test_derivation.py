from pathlib import Path

from testcase_generator.derivation import (
    NO_ERROR,
    NO_MESSAGE,
    conditional_cases,
    confirm_case,
    derive,
    field_cases,
    field_precondition,
    fields_in_text,
    is_contradictory,
    length_bounds,
    match_messages,
    normal_value,
    rephrase_negation,
    sort_issues,
    split_conditional,
)
from testcase_generator.models import (
    CaseKind,
    CaseRow,
    Constraint,
    ConstraintKind,
    ErrorEntry,
    Field,
    Issue,
    Rule,
    Spec,
)
from testcase_generator.spec_parser import parse_spec

REQUIRED = Constraint(ConstraintKind.REQUIRED)
EMAIL = Constraint(ConstraintKind.EMAIL)


def min_len(n: int) -> Constraint:
    return Constraint(ConstraintKind.MIN_LENGTH, n)


def max_len(n: int) -> Constraint:
    return Constraint(ConstraintKind.MAX_LENGTH, n)


EMAIL_FIELD = Field("メールアドレス", [REQUIRED, EMAIL, max_len(100)], line=4)
PASSWORD_FIELD = Field("パスワード", [REQUIRED, min_len(8), max_len(64)], line=5)
SAMPLE_FIELDS = [EMAIL_FIELD, PASSWORD_FIELD]


def test_sample_email_cases_match_tc001_to_tc005():
    pre = "パスワードに正常値を入力済み"
    cases, issues = field_cases(
        EMAIL_FIELD, SAMPLE_FIELDS, "メールアドレスを入力してください"
    )
    assert cases == [
        CaseRow(
            CaseKind.FIELD_NORMAL, pre, "メールアドレス = user@example.com", NO_ERROR
        ),
        CaseRow(
            CaseKind.BOUNDARY, pre, "メールアドレス = メール形式で100文字", NO_ERROR
        ),
        CaseRow(
            CaseKind.BOUNDARY, pre, "メールアドレス = メール形式で101文字", NO_MESSAGE
        ),
        CaseRow(
            CaseKind.REQUIRED_MISSING,
            pre,
            "メールアドレス = 未入力",
            "「メールアドレスを入力してください」が表示される",
        ),
        CaseRow(
            CaseKind.INVALID_FORMAT, pre, "メールアドレス = @ を含まない値", NO_MESSAGE
        ),
    ]
    assert issues == []


def test_sample_password_cases_match_tc006_to_tc011():
    pre = "メールアドレスに正常値を入力済み"
    cases, issues = field_cases(
        PASSWORD_FIELD, SAMPLE_FIELDS, "パスワードを入力してください"
    )
    assert cases == [
        CaseRow(CaseKind.FIELD_NORMAL, pre, "パスワード = 36文字", NO_ERROR),
        CaseRow(CaseKind.BOUNDARY, pre, "パスワード = 7文字", NO_MESSAGE),
        CaseRow(CaseKind.BOUNDARY, pre, "パスワード = 8文字", NO_ERROR),
        CaseRow(CaseKind.BOUNDARY, pre, "パスワード = 64文字", NO_ERROR),
        CaseRow(CaseKind.BOUNDARY, pre, "パスワード = 65文字", NO_MESSAGE),
        CaseRow(
            CaseKind.REQUIRED_MISSING,
            pre,
            "パスワード = 未入力",
            "「パスワードを入力してください」が表示される",
        ),
    ]
    assert issues == []


def test_precondition_single_field_is_none():
    assert field_precondition([EMAIL_FIELD], EMAIL_FIELD) == "なし"


def test_precondition_joins_other_fields_in_order():
    a, b, c = Field("A", [], 1), Field("B", [], 2), Field("C", [], 3)
    assert field_precondition([a, b, c], b) == "A・Cに正常値を入力済み"


def test_lower_bound_only():
    field = Field("名前", [min_len(8)], 3)
    cases, _ = field_cases(field, [field], None)
    assert [(c.kind, c.input, c.expected) for c in cases] == [
        (CaseKind.FIELD_NORMAL, "名前 = 12文字", NO_ERROR),
        (CaseKind.BOUNDARY, "名前 = 7文字", NO_MESSAGE),
        (CaseKind.BOUNDARY, "名前 = 8文字", NO_ERROR),
    ]


def test_upper_bound_only():
    field = Field("名前", [max_len(10)], 3)
    cases, _ = field_cases(field, [field], None)
    assert [(c.kind, c.input, c.expected) for c in cases] == [
        (CaseKind.FIELD_NORMAL, "名前 = 5文字", NO_ERROR),
        (CaseKind.BOUNDARY, "名前 = 10文字", NO_ERROR),
        (CaseKind.BOUNDARY, "名前 = 11文字", NO_MESSAGE),
    ]


def test_field_without_constraints_has_only_normal_case():
    field = Field("備考", [], 3)
    cases, issues = field_cases(field, [field], None)
    assert cases == [
        CaseRow(CaseKind.FIELD_NORMAL, "なし", "備考 = 任意の値", NO_ERROR)
    ]
    assert issues == []


def test_contradictory_field_skips_boundaries_and_reports_issue():
    field = Field("名前", [REQUIRED, min_len(20), max_len(10)], 7)
    assert is_contradictory(field) is True
    cases, issues = field_cases(field, [field], "名前を入力してください")
    assert [(c.kind, c.input) for c in cases] == [
        (CaseKind.FIELD_NORMAL, "名前 = 15文字"),
        (CaseKind.REQUIRED_MISSING, "名前 = 未入力"),
    ]
    assert issues == [
        Issue(7, "矛盾した制約（7行目）：名前の「20文字以上」と「最大10文字」")
    ]


def test_required_without_message_uses_no_message():
    field = Field("名前", [REQUIRED], 3)
    cases, _ = field_cases(field, [field], None)
    assert cases[-1] == CaseRow(
        CaseKind.REQUIRED_MISSING, "なし", "名前 = 未入力", NO_MESSAGE
    )


def test_length_bounds_uses_first_of_same_kind():
    field = Field("名前", [max_len(10), min_len(2), max_len(20), min_len(5)], 3)
    assert length_bounds(field) == (2, 10)
    assert is_contradictory(field) is False


def test_lower_bound_zero_makes_minus_one_case():
    field = Field("備考", [min_len(0)], 3)
    cases, _ = field_cases(field, [field], None)
    assert [c.input for c in cases if c.kind is CaseKind.BOUNDARY] == [
        "備考 = -1文字",
        "備考 = 0文字",
    ]


def test_normal_value_email_wins_over_length():
    assert normal_value(EMAIL_FIELD) == "user@example.com"


# --- ルール系ケース（タスク 005） ---

RULE_LOGIN = Rule(
    "登録済みのメールアドレスとパスワードが一致したらログイン成功", True, 8
)
RULE_HIDE = Rule("パスワードは画面に表示しない", False, 9)
LOGIN_ERROR = "メールアドレスまたはパスワードが正しくありません"


def test_sample_rule1_matches_tc012_and_tc013():
    cases = conditional_cases(RULE_LOGIN, SAMPLE_FIELDS, LOGIN_ERROR)
    assert cases == [
        CaseRow(
            CaseKind.RULE_SATISFIED,
            "ユーザーが登録済み",
            "メールアドレス = 登録済みの値、パスワード = 一致する値",
            "ログイン成功",
        ),
        CaseRow(
            CaseKind.RULE_UNSATISFIED,
            "ユーザーが登録済み",
            "メールアドレス・パスワード = 一致しない組み合わせ",
            "「メールアドレスまたはパスワードが正しくありません」が表示される",
        ),
    ]


def test_sample_rule2_matches_tc014():
    assert confirm_case(RULE_HIDE, SAMPLE_FIELDS) == CaseRow(
        CaseKind.RULE_CONFIRM,
        "なし",
        "パスワード = 任意の値を入力",
        "パスワードが画面に表示されない",
    )


def test_split_conditional_uses_first_tara():
    assert split_conditional("AたらBたらC") == ("A", "BたらC")


def test_generic_conditional_with_field():
    rule = Rule("パスワードを5回間違えたらアカウントをロック", True, 8)
    cond = "条件「パスワードを5回間違えた」"
    assert conditional_cases(rule, SAMPLE_FIELDS, None) == [
        CaseRow(
            CaseKind.RULE_SATISFIED,
            "なし",
            f"パスワード = {cond}を満たす値",
            "アカウントをロック",
        ),
        CaseRow(
            CaseKind.RULE_UNSATISFIED,
            "なし",
            f"パスワード = {cond}を満たさない値",
            NO_MESSAGE,
        ),
    ]


def test_generic_conditional_without_field_omits_name():
    rule = Rule("時刻が0時になったらセッションを切る", True, 8)
    satisfied, unsatisfied = conditional_cases(rule, SAMPLE_FIELDS, None)
    assert satisfied.input == "条件「時刻が0時になった」を満たす値"
    assert unsatisfied.input == "条件「時刻が0時になった」を満たさない値"


def test_generic_conditional_joins_fields_in_text_order():
    rule = Rule("パスワードとメールアドレスを送信したら完了", True, 8)
    satisfied, _ = conditional_cases(rule, SAMPLE_FIELDS, None)
    assert satisfied.input.startswith("パスワード・メールアドレス = 条件「")


def test_registered_without_match_uses_generic_form():
    rule = Rule("登録済みのメールアドレスを入力したらリセットメールを送信", True, 8)
    satisfied, unsatisfied = conditional_cases(rule, SAMPLE_FIELDS, None)
    assert satisfied.precondition == "ユーザーが登録済み"
    assert unsatisfied.precondition == "ユーザーが登録済み"
    assert satisfied.input == (
        "メールアドレス = 条件「登録済みのメールアドレスを入力した」を満たす値"
    )


def test_match_with_one_field():
    rule = Rule("登録済みのメールアドレスと一致したらログイン成功", True, 8)
    satisfied, unsatisfied = conditional_cases(rule, SAMPLE_FIELDS, None)
    assert satisfied.input == "メールアドレス = 登録済みの値"
    assert unsatisfied.input == "メールアドレス = 一致しない組み合わせ"


def test_match_without_field_uses_generic_form():
    rule = Rule("合言葉が一致したら入室できる", True, 8)
    satisfied, unsatisfied = conditional_cases(rule, SAMPLE_FIELDS, None)
    assert satisfied.precondition == "なし"
    assert satisfied.input == "条件「合言葉が一致した」を満たす値"
    assert unsatisfied.input == "条件「合言葉が一致した」を満たさない値"


def test_unsatisfied_without_message_uses_no_message():
    _, unsatisfied = conditional_cases(RULE_LOGIN, SAMPLE_FIELDS, None)
    assert unsatisfied.expected == NO_MESSAGE


def test_fields_in_text_prefers_longer_name_and_skips_overlap():
    fields = [Field("パスワード", [], 1), Field("パスワード確認", [], 2)]
    assert fields_in_text("パスワード確認とパスワードが一致", fields) == [
        "パスワード確認",
        "パスワード",
    ]


def test_fields_in_text_counts_same_name_once():
    text = "メールアドレスが空でなくメールアドレスとパスワードが一致"
    assert fields_in_text(text, SAMPLE_FIELDS) == ["メールアドレス", "パスワード"]


def test_rephrase_negation():
    assert rephrase_negation("パスワードは画面に表示しない") == (
        "パスワードが画面に表示されない"
    )
    assert rephrase_negation("ログを出力する") == "ログを出力する"


def test_confirm_case_without_field_uses_none_input():
    rule = Rule("ログイン履歴を記録する", False, 9)
    assert confirm_case(rule, SAMPLE_FIELDS) == CaseRow(
        CaseKind.RULE_CONFIRM, "なし", "なし", "ログイン履歴を記録する"
    )


# --- メッセージ対応付けと derive（タスク 006） ---

SAMPLE = Path(__file__).parent.parent / "examples" / "spec_sample.md"
ERR_EMAIL = ErrorEntry("メールアドレス未入力", "メールアドレスを入力してください", 12)
ERR_PASSWORD = ErrorEntry("パスワード未入力", "パスワードを入力してください", 13)
ERR_LOGIN = ErrorEntry("一致するユーザーがいない", LOGIN_ERROR, 14)


def make_spec(fields, rules, errors, issues=()) -> Spec:
    return Spec("テスト", list(fields), list(rules), list(errors), list(issues))


def test_sample_derive_matches_golden_kinds_and_issues():
    result = derive(parse_spec(SAMPLE.read_text(encoding="utf-8")))
    K = CaseKind
    assert [c.kind for c in result.cases] == [
        K.FIELD_NORMAL, K.BOUNDARY, K.BOUNDARY, K.REQUIRED_MISSING, K.INVALID_FORMAT,
        K.FIELD_NORMAL, K.BOUNDARY, K.BOUNDARY, K.BOUNDARY, K.BOUNDARY,
        K.REQUIRED_MISSING,
        K.RULE_SATISFIED, K.RULE_UNSATISFIED, K.RULE_CONFIRM,
    ]  # fmt: skip
    expected = [c.expected for c in result.cases]
    assert expected[3] == "「メールアドレスを入力してください」が表示される"
    assert expected[10] == "「パスワードを入力してください」が表示される"
    assert expected[12] == f"「{LOGIN_ERROR}」が表示される"
    assert result.issues == ["失敗が何回続いたらロックするかは未定（要確認にしたい例）"]


def test_sample_match_messages():
    mapping = match_messages(
        SAMPLE_FIELDS, [RULE_LOGIN, RULE_HIDE], [ERR_EMAIL, ERR_PASSWORD, ERR_LOGIN]
    )
    assert mapping.required == {
        "メールアドレス": "メールアドレスを入力してください",
        "パスワード": "パスワードを入力してください",
    }
    assert mapping.rule_messages == [LOGIN_ERROR]
    assert mapping.unmatched == []


def test_extra_error_line_becomes_issue():
    extra = ErrorEntry("サーバーが落ちている", "時間をおいてください", 15)
    result = derive(make_spec(SAMPLE_FIELDS, [RULE_LOGIN], [ERR_LOGIN, extra]))
    assert result.issues == [
        "対応するケースがない例外・エラー（15行目）：サーバーが落ちている"
    ]


def test_extra_conditional_rule_gets_no_message():
    rule2 = Rule("パスワードを5回間違えたらアカウントをロック", True, 9)
    result = derive(make_spec(SAMPLE_FIELDS, [RULE_LOGIN, rule2], [ERR_LOGIN]))
    unsatisfied = [c for c in result.cases if c.kind is CaseKind.RULE_UNSATISFIED]
    assert [c.expected for c in unsatisfied] == [
        f"「{LOGIN_ERROR}」が表示される",
        NO_MESSAGE,
    ]


def test_missing_line_for_non_required_or_unknown_field_is_unmatched():
    memo = Field("備考", [max_len(10)], 6)
    errors = [
        ErrorEntry("備考未入力", "備考を入力してください", 12),
        ErrorEntry("住所未入力", "住所を入力してください", 13),
        ERR_LOGIN,
    ]
    mapping = match_messages([memo], [RULE_LOGIN], errors)
    assert mapping.required == {}
    assert mapping.rule_messages == [LOGIN_ERROR]
    assert mapping.unmatched == errors[:2]


def test_duplicate_missing_line_uses_first_and_leaves_rest():
    dup = ErrorEntry("メールアドレス未入力", "別のメッセージ", 13)
    mapping = match_messages(SAMPLE_FIELDS, [], [ERR_EMAIL, dup])
    assert mapping.required == {"メールアドレス": "メールアドレスを入力してください"}
    assert mapping.unmatched == [dup]


def test_sort_issues_is_stable_with_none_last():
    a, b, c, d = Issue(None, "a"), Issue(9, "b"), Issue(3, "c"), Issue(9, "d")
    assert sort_issues([a, b, c, d]) == [c, b, d, a]


def test_derive_merges_issues_from_parser_and_derivation():
    contradictory = Field("名前", [min_len(20), max_len(10)], 5)
    parser_issues = [
        Issue(5, "解釈できない制約語（5行目）：名前の「半角」"),
        Issue(14, "※の未定事項"),
        Issue(None, "見出し・節がない：## 処理ルール"),
    ]
    extra = ErrorEntry("サーバーが落ちている", "時間をおいてください", 12)
    result = derive(make_spec([contradictory], [], [extra], parser_issues))
    assert result.issues == [
        "解釈できない制約語（5行目）：名前の「半角」",
        "矛盾した制約（5行目）：名前の「20文字以上」と「最大10文字」",
        "対応するケースがない例外・エラー（12行目）：サーバーが落ちている",
        "※の未定事項",
        "見出し・節がない：## 処理ルール",
    ]
