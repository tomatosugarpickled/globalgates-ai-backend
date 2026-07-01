import unittest

import main


class MainAppTest(unittest.TestCase):
    def test_category_predict_route_is_registered(self):
        route_paths = {route.path for route in main.app.routes}
        self.assertIn("/api/ai/category/predict", route_paths)
