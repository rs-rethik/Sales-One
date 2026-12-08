import "@fontsource-variable/plus-jakarta-sans";
import "./index.css";
import "./theme.css";
// before the router: the phone's Back closes sheets before the router sees it (utils/back.js)
import "./utils/back";

import { createApp } from "vue";
import { FrappeUI, setConfig, frappeRequest } from "frappe-ui";
import App from "./App.vue";

setConfig("resourceFetcher", frappeRequest);

async function start() {
	// The router reads the boot data, so load it only once window.sales_boot is set.
	const { default: router } = await import("./router");
	const app = createApp(App);
	app.use(FrappeUI, { socketio: false });
	app.use(router);
	app.mount("#app");
}

if (import.meta.env.DEV) {
	// `yarn dev`: fetch the boot data the built page would carry.
	frappeRequest({ url: "/api/method/sales_one.www.sales.get_context_for_dev" }).then(
		(values) => {
			for (const key in values) window[key] = values[key];
			start();
		}
	);
} else {
	start();
}

// Installable app: the service worker (only in a build; the dev server has no /sales/sw.js).
if ("serviceWorker" in navigator && !import.meta.env.DEV) {
	window.addEventListener("load", () => {
		navigator.serviceWorker.register("/sales/sw.js", { scope: "/sales/" }).catch(() => {});
	});
}
