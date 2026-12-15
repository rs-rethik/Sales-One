import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import path from "path";

// Built into sales_one/public/frontend and served at /sales (www/sales.py),
// the same way Frappe CRM and Pranera Connect serve their apps.
export default defineConfig(async () => {
	const { default: frappeui } = await import("frappe-ui/vite");
	return {
		plugins: [
			frappeui({
				frappeProxy: true,
				lucideIcons: true,
				jinjaBootData: true,
				buildConfig: {
					outDir: "../sales_one/public/frontend",
					emptyOutDir: true,
					indexHtmlPath: "../sales_one/www/sales.html",
				},
			}),
			vue(),
		],
		resolve: {
			alias: {
				"@": path.resolve(import.meta.dirname, "src"),
			},
			dedupe: ["vue", "vue-router", "frappe-ui"],
		},
		optimizeDeps: {
			include: ["feather-icons", "tailwind.config.js"],
		},
	};
});
