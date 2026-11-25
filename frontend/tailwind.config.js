import frappeUIPreset from "frappe-ui/tailwind";

export default {
	presets: [frappeUIPreset],
	content: [
		"./index.html",
		"./src/**/*.{vue,js,ts}",
		"./node_modules/frappe-ui/src/**/*.{vue,js,ts}",
		"./node_modules/frappe-ui/frappe/**/*.{vue,js,ts}",
	],
	theme: {
		extend: {
			// Sales One's blue (src/theme.css): solid actions, selected chips and tabs, the navy hero card
			colors: {
				brand: {
					DEFAULT: "var(--brand)",
					soft: "var(--brand-soft)",
					ink: "var(--brand-ink)",
					navy: "var(--brand-navy)",
					"navy-ink": "var(--brand-navy-ink)",
				},
			},
		},
	},
	plugins: [],
};
