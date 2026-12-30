// A list's pages, as in Frappe's own list: 20, 100, 500 or 2500 rows, and Load more adds as many again.
// The size and how far the list was read stay until the app is closed or reloaded, so Back finds the
// same rows.
import { computed, reactive, ref } from "vue";
import { isRoomy } from "@/desktop";
import { errorText } from "@/utils/api";
import { toast } from "@/utils/toast";

export const PAGE_SIZES = [20, 100, 500, 2500];
const usualSize = () => (isRoomy.value ? 100 : 20);
const MAX_ROWS = PAGE_SIZES.at(-1);

// { size, question, wanted } by list: the rows wanted are of that question (its filters and order)
const lists = {};
function pagesOf(name) {
	lists[name] ||= reactive({ size: usualSize(), question: "", wanted: 0 });
	return lists[name];
}

// `name` says which list, `question` its filters and order as text, and `read(start, limit)` asks the
// server for { rows, … }. `data` and `load` are the screen's own (utils/kept.js), which reads with
// `readPages`. `countOf(data)` is how many the whole list has.
export function useListPages({ name, question, read, data, load, countOf = (d) => d.count }) {
	const pages = computed(() => pagesOf(name()));
	const adding = ref(false);
	const rows = computed(() => data.value?.rows || []);
	const count = computed(() => {
		if (!data.value) return 0;
		return data.value.ended ? rows.value.length : countOf(data.value) || 0;
	});

	// the first page, or as many rows as were on the screen when the same list is read again
	function readPages() {
		const now = question();
		if (pages.value.question !== now)
			Object.assign(pages.value, { question: now, wanted: pages.value.size });
		return read(0, Math.min(pages.value.wanted, MAX_ROWS));
	}

	const size = computed({
		get: () => pages.value.size,
		set(value) {
			Object.assign(pages.value, { size: value, wanted: value });
			load();
		},
	});

	// the next page, under the rows shown
	async function more() {
		const shown = data.value;
		const from = pages.value;
		adding.value = true;
		try {
			const next = await read(shown.rows.length, from.size);
			// another list was asked for meanwhile, or this one was read again
			if (data.value !== shown) return;
			const names = new Set(shown.rows.map((row) => row.name));
			const fresh = next.rows.filter((row) => !names.has(row.name));
			// nothing new came: the list changed meanwhile, and ends here
			Object.assign(shown, next, {
				rows: [...shown.rows, ...fresh],
				ended: !fresh.length,
			});
			from.wanted = shown.rows.length;
		} catch (e) {
			toast.error("More couldn't be loaded", errorText(e, "Try again."));
		} finally {
			adding.value = false;
		}
	}

	return { rows, count, size, adding, more, readPages };
}
