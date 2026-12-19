from cogs.music.cookies import cookie_report

ROW = ".youtube.com\tTRUE\t/\tTRUE\t{expiry}\t{name}\tsecret-value"


def text(*cookies):
    return "# Netscape HTTP Cookie File\n" + "\n".join(ROW.format(name=n, expiry=e) for n, e in cookies)


def test_logged_in_cookies():
    report = cookie_report(text(("__Secure-3PSID", 2000), ("PREF", 500)), now=1000)
    assert "2 cookies" in report and "connecté" in report and "1 expiré" in report
    assert "secret-value" not in report


def test_not_logged_in_or_wrong_file():
    assert "pas de compte connecté" in cookie_report(text(("PREF", 2000)), now=1000)
    assert "aucun cookie youtube.com" in cookie_report(".google.com\tTRUE\t/\tTRUE\t0\tSID\tx", now=1000)
