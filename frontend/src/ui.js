import { reactive } from "vue";

// App-wide UI state.
export const ui = reactive({
	// a photo shown full screen to zoom into (PhotoViewer): { src, alt }
	photo: null,
	// main pages showing their title in the top bar (PageBody); the brand steps aside meanwhile
	barTitles: 0,
});

export function showPhoto(src, alt = "") {
	if (src) ui.photo = { src, alt };
}
