import unittest
from browser_policy import BrowserPolicy, ReadOnlyPage, ActionDenied


class FakeLocator:
    def inner_text(self):
        return "Example page"
    def get_attribute(self, name):
        return "Read-only"


class FakePage:
    url = "https://sample.invalid/records"
    def __init__(self):
        self.visited = []
    def goto(self, url, wait_until):
        self.visited.append((url, wait_until))
    def locator(self, selector):
        return FakeLocator()


class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.page = FakePage()
        self.policy = BrowserPolicy(frozenset({"sample.invalid"}))
        self.agent = ReadOnlyPage(self.page, self.policy)

    def test_allowlisted_navigation_and_read(self):
        self.agent.navigate("https://sample.invalid/records")
        self.assertEqual(self.agent.read_text("h1"), "Example page")
        self.assertEqual(self.agent.read_attribute("a", "title"), "Read-only")

    def test_external_host_and_http_rejected(self):
        for url in ("https://elsewhere.invalid/", "http://sample.invalid/", "https://sample.invalid:8443/"):
            with self.assertRaises(ActionDenied):
                self.agent.navigate(url)
        self.assertEqual(self.page.visited, [])

    def test_write_and_auth_actions_never_authorized(self):
        for action in ("click", "fill", "submit", "upload", "delete", "send", "otp", "captcha"):
            with self.assertRaises(ActionDenied):
                self.policy.check(action, "https://sample.invalid/")

    def test_attribute_allowlist(self):
        with self.assertRaises(ActionDenied):
            self.agent.read_attribute("input", "value")


if __name__ == "__main__":
    unittest.main()
