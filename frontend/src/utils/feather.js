// Stands in for the feather-icons package (vite.config.js): name icons "lucide-…" instead. An old Feather
// name shows a circle, as frappe-ui does for a name it does not know.
export default {
	icons: {
		circle: {
			attrs: { class: "feather feather-circle", viewBox: "0 0 24 24" },
			contents: '<circle cx="12" cy="12" r="10"></circle>',
		},
	},
};
