import { computed, ref, watch } from "vue";
import { errorText, post } from "@/utils/api";

// The Fix button of a reply box: the typed text with its spelling and grammar corrected by Sales
// One's AI (sales_one/fix.py). Undo puts the user's own text back until they edit the fixed one.
export function useFix(text, channel) {
	const fixing = ref(false);
	const error = ref("");
	const before = ref(null);
	let fixed = "";

	watch(text, (value) => {
		if (before.value !== null && value !== fixed) before.value = null;
	});

	async function fix() {
		if (!text.value.trim() || fixing.value) return;
		fixing.value = true;
		error.value = "";
		try {
			const result = await post("sales_one.api.ai.fix_text", { text: text.value, channel });
			if (result === text.value.trim()) return;
			before.value = text.value;
			fixed = result;
			text.value = result;
		} catch (e) {
			error.value = errorText(e, "Fix didn't work. Your message is unchanged.");
		} finally {
			fixing.value = false;
		}
	}

	function undo() {
		text.value = before.value;
		before.value = null;
	}

	return { fix, undo, fixing, error, canUndo: computed(() => before.value !== null) };
}
