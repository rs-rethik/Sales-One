import frappeUIPreset from "frappe-ui/tailwind";

// Sales One's design tokens as Tailwind names. The values live in src/theme.css (one place, light and
// dark); a component uses these names and never a hex colour or a pixel value of its own.
export default {
	presets: [frappeUIPreset],
	content: [
		"./index.html",
		"./src/**/*.{vue,js,ts}",
		// frappe-ui's components, without its examples, its tests and the parts Sales One does not use:
		// their classes and icons were most of the CSS a phone downloads first. Take a line out here
		// when the app starts to use that part.
		"./node_modules/frappe-ui/src/components/**/*.{vue,js,ts}",
		"!./node_modules/frappe-ui/src/components/**/stories/**",
		"!./node_modules/frappe-ui/src/components/**/*.{playground,story,cy,test}.*",
		"!./node_modules/frappe-ui/src/components/{Charts,CodeEditor,TextEditor}/**",
	],
	// frappe-ui keeps the styles of its text editor even when no screen has one
	safelist: [],
	theme: {
		extend: {
			colors: {
				// WhatsApp's greens: solid actions, selected chips and tabs, the dark green card
				brand: {
					DEFAULT: "var(--brand)",
					soft: "var(--brand-soft)",
					ink: "var(--brand-ink)",
					navy: "var(--brand-navy)",
					"navy-ink": "var(--brand-navy-ink)",
				},
				// meaning: text-success on bg-success-soft, and so on
				success: { DEFAULT: "var(--success)", soft: "var(--success-soft)" },
				warning: { DEFAULT: "var(--warning)", soft: "var(--warning-soft)" },
				danger: { DEFAULT: "var(--danger)", soft: "var(--danger-soft)" },
				canvas: "var(--app-canvas)",
				// a page's title, green as the Chat tab's "Inbox"
				title: "var(--title)",
				// the Gmail look of the email screens (theme.css)
				gm: {
					blue: "var(--gm-blue)",
					"blue-soft": "var(--gm-blue-soft)",
					"blue-ink": "var(--gm-blue-ink)",
					text: "var(--gm-text)",
					muted: "var(--gm-muted)",
					faint: "var(--gm-faint)",
					surface: "var(--gm-surface)",
					canvas: "var(--gm-canvas)",
					search: "var(--gm-search)",
					hover: "var(--gm-hover)",
					divider: "var(--gm-divider)",
					red: "var(--gm-red)",
				},
				// the WhatsApp look of the Chat screens and the bottom bar (theme.css)
				wa: {
					green: "var(--wa-green)",
					"green-deep": "var(--wa-green-deep)",
					pill: "var(--wa-pill)",
					"pill-ink": "var(--wa-pill-ink)",
					text: "var(--wa-text)",
					muted: "var(--wa-muted)",
					icon: "var(--wa-icon)",
					panel: "var(--wa-panel)",
					chip: "var(--wa-chip)",
					divider: "var(--wa-divider)",
					"chat-bg": "var(--wa-chat-bg)",
					in: "var(--wa-in)",
					out: "var(--wa-out)",
					"tick-read": "var(--wa-tick-read)",
					day: "var(--wa-day)",
				},
			},
			// frappe-ui's sizes stay for text (xs 12, sm 13, base 14, lg 16); these two name the headings
			fontSize: {
				title: [
					"1.375rem",
					{ lineHeight: "1.75rem", letterSpacing: "-0.01em", fontWeight: "600" },
				],
				display: [
					"1.625rem",
					{ lineHeight: "2rem", letterSpacing: "-0.02em", fontWeight: "600" },
				],
			},
			borderRadius: {
				control: "var(--radius-control)",
				field: "var(--radius-field)",
				card: "var(--radius-card)",
				pill: "var(--radius-pill)",
			},
			spacing: {
				gutter: "var(--space-gutter)",
				section: "var(--space-section)",
				card: "var(--space-card)",
				tap: "var(--tap-min)",
			},
			boxShadow: {
				card: "var(--shadow-card)",
				raised: "var(--shadow-raised)",
				overlay: "var(--shadow-overlay)",
				focus: "var(--focus-ring)",
			},
			transitionDuration: {
				DEFAULT: "var(--duration-fast)",
				fast: "var(--duration-fast)",
				base: "var(--duration-base)",
				slow: "var(--duration-slow)",
			},
			transitionTimingFunction: {
				DEFAULT: "var(--ease-standard)",
				standard: "var(--ease-standard)",
				exit: "var(--ease-exit)",
			},
		},
	},
	plugins: [],
};
