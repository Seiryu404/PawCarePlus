import ast
import pathlib
import unittest


class TestCustomTkinterUIWiring(unittest.TestCase):
    def test_dialog_methods_used_by_app_are_defined(self):
        app_path = pathlib.Path(__file__).resolve().parents[1] / "pawcare" / "app.py"
        tree = ast.parse(app_path.read_text(encoding="utf-8"))
        app_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "PawCareApp")
        methods = {node.name for node in app_class.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.assertIn("show_dialog", methods)
        self.assertIn("ask_dialog", methods)

    def test_registration_handler_calls_registered_service_and_feedback(self):
        app_path = pathlib.Path(__file__).resolve().parents[1] / "pawcare" / "app.py"
        tree = ast.parse(app_path.read_text(encoding="utf-8"))
        app_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "PawCareApp")
        handler = next(node for node in app_class.body if isinstance(node, ast.FunctionDef) and node.name == "_register_customer")
        calls = {n.func.attr for n in ast.walk(handler) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertIn("register_customer", calls)
        self.assertIn("show_dialog", calls)
        self.assertIn("show_login", calls)

    def test_sales_report_uses_interactive_infographic_not_static_table_only(self):
        app_path = pathlib.Path(__file__).resolve().parents[1] / "pawcare" / "app.py"
        source = app_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        app_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "PawCareApp")
        methods = {node.name: node for node in app_class.body if isinstance(node, ast.FunctionDef)}
        self.assertIn("_draw_sales_infographic", methods)
        self.assertIn("_change_sales_period", methods)
        report_source = ast.get_source_segment(source, methods["page_reports"])
        self.assertIn("CTkSegmentedButton", report_source)
        self.assertIn("tk.Canvas", report_source)
        self.assertIn("Layanan Terlaris", report_source)
        self.assertIn("Sorotan Bisnis", report_source)

    def test_scroll_viewport_is_persistent_and_only_page_children_are_cleared(self):
        app_path = pathlib.Path(__file__).resolve().parents[1] / "pawcare" / "app.py"
        source = app_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        app_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "PawCareApp")
        methods = {node.name: node for node in app_class.body if isinstance(node, ast.FunctionDef)}
        self.assertIn("_create_content_area", methods)
        build_source = ast.get_source_segment(source, methods["_build_shell"])
        self.assertIn("CTkScrollableFrame", build_source)
        self.assertIn("self.content_scroll.grid(row=1, column=0, sticky=\"nsew\")", build_source)
        self.assertIn("self.content = ctk.CTkFrame(", build_source)
        show_page_source = ast.get_source_segment(source, methods["show_page"])
        self.assertIn("self._create_content_area()", show_page_source)
        self.assertIn("HALAMAN GAGAL DIMUAT", show_page_source)
        content_builder_source = ast.get_source_segment(source, methods["_create_content_area"])
        self.assertIn("self.content.winfo_children()", content_builder_source)
        self.assertNotIn("self.content.destroy()", content_builder_source)
        self.assertNotIn("self.content_scroll.destroy()", content_builder_source)

    def test_navigation_never_uses_transparent_as_button_border_color(self):
        app_path = pathlib.Path(__file__).resolve().parents[1] / "pawcare" / "app.py"
        tree = ast.parse(app_path.read_text(encoding="utf-8"))
        invalid_border_values = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for keyword in node.keywords:
                    if keyword.arg == "border_color":
                        value = keyword.value
                        if isinstance(value, ast.Constant) and value.value == "transparent":
                            invalid_border_values.append(node.lineno)
                        elif isinstance(value, (ast.IfExp, ast.Dict, ast.List, ast.Tuple)):
                            for child in ast.walk(value):
                                if isinstance(child, ast.Constant) and child.value == "transparent":
                                    invalid_border_values.append(node.lineno)
        self.assertEqual(
            invalid_border_values, [],
            "CustomTkinter border_color cannot be set to 'transparent'.",
        )

    def test_first_page_renders_after_workspace_is_mapped(self):
        app_path = pathlib.Path(__file__).resolve().parents[1] / "pawcare" / "app.py"
        source = app_path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        app_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "PawCareApp")
        methods = {node.name: node for node in app_class.body if isinstance(node, ast.FunctionDef)}
        login_source = ast.get_source_segment(source, methods["_login"])
        self.assertIn("self.after(80", login_source)
        self.assertIn("self._build_shell()", login_source)
        self.assertNotIn("self.show_page(first_page)", login_source)

    def test_photo_assets_are_bundled_and_used_by_dashboard(self):
        project_root = pathlib.Path(__file__).resolve().parents[1]
        app_path = project_root / "pawcare" / "app.py"
        source = app_path.read_text(encoding="utf-8")
        assets = project_root / "assets" / "images"
        expected = ["hero_vet_dog.jpg", "clinic_care.jpg", "pet_golden.jpg",
                    "pet_cat.jpg", "pet_white_dog.jpg", "pet_corgi.jpg"]
        for filename in expected:
            self.assertTrue((assets / filename).is_file(), f"Missing photo asset: {filename}")
        self.assertIn("ctk.CTkImage", source)
        self.assertIn("self._ctk_photo(\"hero_vet_dog\"", source)
        self.assertIn("def page_dashboard(self):", source)

    def test_global_search_uses_clinic_service_data(self):
        app_path = pathlib.Path(__file__).resolve().parents[1] / "pawcare" / "app.py"
        source = app_path.read_text(encoding="utf-8")
        self.assertIn("def _search_everywhere(self, _event=None):", source)
        self.assertIn("self.service.pets()", source)
        self.assertIn("self.service.appointments()", source)
        self.assertIn("self.service.transactions()", source)


if __name__ == "__main__":
    unittest.main()
