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
		build: {
			rolldownOptions: {
				output: {
					// The icons in one file: on their own they are some fifty files of a few hundred bytes,
					// and a phone waits for each.
					codeSplitting: {
						groups: [
							{ name: "vue", test: /node_modules\/(@vue|vue)\//, priority: 2 },
							{ name: "icons", test: /frappe-ui-lucide/, priority: 1 },
						],
					},
				},
			},
		},
		resolve: {
			alias: {
				"@": path.resolve(import.meta.dirname, "src"),
				// frappe-ui's Button carries every Feather icon for old icon names. Sales One names
				// Lucide icons only ("lucide-user"), so the phone does not download the Feather set.
				"feather-icons": path.resolve(import.meta.dirname, "src/utils/feather.js"),
			},
			dedupe: ["vue", "vue-router", "frappe-ui"],
		},
		optimizeDeps: {
			include: ["tailwind.config.js"],
		},
	};
});
