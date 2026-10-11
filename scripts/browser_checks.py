"""Pruebas opcionales de interfaz sobre una base de datos temporal de Django."""

import os
from pathlib import Path

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import expect, sync_playwright


class BrowserChecks(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.artifacts = Path("/tmp/rumbo-preview")
        cls.artifacts.mkdir(exist_ok=True)

    def setUp(self):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            executable_path=os.environ.get("CHROME_PATH"),
            headless=True,
            args=["--no-sandbox", "--disable-gpu"],
            timeout=20000,
        )
        self.context = self.browser.new_context(viewport={"width": 1440, "height": 1080})
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))

    def tearDown(self):
        self.context.close()
        self.browser.close()
        self.playwright.stop()
        self.assertEqual(self.errors, [])

    def register(self):
        self.page.goto(f"{self.live_server_url}/register/")
        self.page.get_by_label("¿Cómo te llamas?").fill("Ana")
        self.page.get_by_label("Correo electrónico", exact=True).fill("ana@example.com")
        self.page.get_by_label("Contraseña", exact=True).fill("My-next-chapter!2026")
        self.page.get_by_role("button", name="Crear mi bitácora").click()
        expect(self.page).to_have_url(f"{self.live_server_url}/")
        expect(self.page.locator("#stat-entries")).to_have_text("0")

    def set_progress(self, value):
        self.page.locator("#goal-progress").evaluate(
            "(element, value) => { element.value = value; "
            "element.dispatchEvent(new Event('input', {bubbles: true})); }",
            str(value),
        )

    def test_desktop_journal_workflow(self):
        self.register()
        self.page.get_by_role("button", name="Definir una meta").click()
        self.page.get_by_label("¿Qué te propones?").fill("Aprender Python")
        self.page.get_by_label("Tu motivación").fill("Crear mis propias herramientas.")
        self.set_progress(40)
        self.page.get_by_role("button", name="Guardar meta", exact=True).click()
        expect(self.page.locator("#stat-active")).to_have_text("1")
        self.page.get_by_role("button", name="Nuevo registro", exact=True).first.click()
        self.page.get_by_label("¿Qué quieres recordar?").fill("Terminé mi primer proyecto")
        self.page.get_by_label("Cuéntalo con tus palabras").fill(
            "Hoy construí algo propio y entendí mejor las clases de Python."
        )
        self.page.get_by_label("Meta relacionada").select_option(label="Aprender Python")
        self.page.get_by_role("button", name="Guardar registro", exact=True).click()
        expect(self.page.locator("#stat-entries")).to_have_text("1")
        expect(self.page.locator("#stat-achievements")).to_have_text("1")
        self.page.screenshot(path=str(self.artifacts / "desktop.png"), full_page=True)

        self.page.get_by_role("link", name="Mi bitácora").click()
        self.page.get_by_role("button", name="Editar registro: Terminé mi primer proyecto").click()
        self.page.get_by_label("¿Qué quieres recordar?").fill("Mi primer proyecto terminado")
        self.page.get_by_role("button", name="Guardar registro", exact=True).click()
        expect(
            self.page.get_by_role("button", name="Editar registro: Mi primer proyecto terminado")
        ).to_be_visible()
        self.page.get_by_label("Buscar registros").fill("inexistente")
        expect(self.page.get_by_text("No encontramos coincidencias")).to_be_visible()
        self.page.get_by_label("Buscar registros").fill("")
        expect(
            self.page.get_by_role("button", name="Editar registro: Mi primer proyecto terminado")
        ).to_be_visible()

        self.page.get_by_role("link", name="Mis metas").click()
        self.page.get_by_role("button", name="Editar meta: Aprender Python").click()
        self.set_progress(100)
        self.page.get_by_role("button", name="Guardar meta", exact=True).click()
        expect(self.page.locator("#stat-completed")).to_have_text("1")
        expect(self.page.locator("#goal-list")).to_contain_text("Completada")
        self.page.get_by_role("button", name="Editar meta: Aprender Python").click()
        self.page.get_by_role("button", name="Eliminar meta", exact=True).click()
        self.page.get_by_role("button", name="Sí, eliminar", exact=True).click()
        expect(self.page.locator("#goal-list")).to_contain_text("¿Qué te gustaría conseguir?")
        self.assertEqual(
            self.context.request.get(f"{self.live_server_url}/api/v1/entries/").json()["count"],
            1,
        )

        self.page.get_by_role("link", name="Mi cuenta personal").click()
        self.page.get_by_label("Nombre", exact=True).fill("Anita")
        self.page.get_by_role("button", name="Guardar cambios").click()
        expect(self.page.locator("#sidebar-name")).to_have_text("Anita")
        self.page.get_by_label("Contraseña actual").fill("My-next-chapter!2026")
        self.page.get_by_label("Nueva contraseña", exact=True).fill("My-second-chapter!2040")
        self.page.get_by_role("button", name="Actualizar contraseña").click()
        expect(self.page.locator("#toast")).to_have_text(
            "Contraseña actualizada. Tu sesión sigue abierta."
        )
        self.page.get_by_role("button", name="Cerrar sesión", exact=True).click()
        expect(self.page).to_have_url(f"{self.live_server_url}/login/")
        self.page.get_by_label("Correo electrónico", exact=True).fill("ana@example.com")
        self.page.get_by_label("Contraseña", exact=True).fill("My-second-chapter!2040")
        self.page.get_by_role("button", name="Entrar a mi espacio").click()
        expect(self.page).to_have_url(f"{self.live_server_url}/")
        expect(self.page.locator("#greeting-name")).to_have_text("Anita")

    def test_mobile_navigation_and_layout(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.page.goto(f"{self.live_server_url}/login/")
        self.page.screenshot(path=str(self.artifacts / "mobile-login.png"), full_page=True)
        self.register()
        self.page.screenshot(path=str(self.artifacts / "mobile.png"), full_page=True)
        self.assertTrue(
            self.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        )
        self.page.get_by_role("button", name="Abrir menú").click()
        self.page.get_by_role("link", name="Mis metas").click()
        expect(self.page.locator("#section-metas")).to_be_visible()
        expect(self.page.locator("#sidebar")).not_to_have_class("sidebar open")
        self.page.get_by_role("button", name="Nueva meta", exact=True).click()
        self.page.get_by_label("¿Qué te propones?").fill("Una meta desde el móvil")
        self.page.get_by_role("button", name="Guardar meta", exact=True).click()
        expect(self.page.locator("#goal-list")).to_contain_text("Una meta desde el móvil")
        self.assertTrue(
            self.page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        )
