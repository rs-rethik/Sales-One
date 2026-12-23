import "./index.css";
import "./theme.css";
// before the router: the phone's Back closes sheets before the router sees it (utils/back.js)
import "./utils/back";
import "./utils/same-user";

import { createApp } from "vue";
import { frappeRequest } from "frappe-ui";
import App from "./App.vue";

async function start() {
	// The router reads the boot data, so load it only once window.sales_boot is set.
	const { default: router } = await import("./router");
	const app = createApp(App);
	// not frappe-ui's own plugin: it brings resources and socket.io, which the app does not use from it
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
