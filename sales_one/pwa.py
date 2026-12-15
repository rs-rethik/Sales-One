"""Serve Sales One's service worker inside the app's own URL scope.

A service worker controls only the path it is served from (or below) unless the response carries
``Service-Worker-Allowed``. The file lives under ``/assets/sales_one/pwa/``, which cannot control
``/sales/``, so the same file is served at ``/sales/sw.js`` (hooks.py routes it to the ``sales_sw``
endpoint) with that header. The app version goes into the file, so a release clears the old cache.
The same way as Pranera Connect's /whatsapp/sw.js (periskope_connector/pwa.py)."""

import os

import frappe
from frappe.website.page_renderers.base_renderer import BaseRenderer
from werkzeug.wrappers import Response

ENDPOINT = "sales_sw"
SCOPE = "/sales/"


class ServiceWorkerRenderer(BaseRenderer):
	def __init__(self, path=None, http_status_code=None):
		super().__init__(path=path, http_status_code=http_status_code)
		self.file_path = frappe.get_app_path("sales_one", "public", "pwa", "sw.js")

	def can_render(self):
		return self.path == ENDPOINT and os.path.isfile(self.file_path)

	def render(self):
		from sales_one import __version__

		# a fixed file inside the app, no user input in the path
		with open(self.file_path, encoding="utf-8") as f:  # nosemgrep
			body = f.read().replace("__VERSION__", __version__)
		response = Response(body)
		response.mimetype = "text/javascript"
		response.headers["Service-Worker-Allowed"] = SCOPE
		response.headers["Cache-Control"] = "no-cache, must-revalidate"
		return response
