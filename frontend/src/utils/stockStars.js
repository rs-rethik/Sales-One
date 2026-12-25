// The fabric and colour pairs this user starred on the Stock page (sales_one/stock_saved.py).
import { reactive } from "vue";
import { post } from "@/utils/api";

const stars = reactive(new Set());
const key = (fabric, colour) => `${fabric}\n${colour || ""}`.toUpperCase();

export function setStars(pairs) {
	stars.clear();
	for (const [fabric, colour] of pairs || []) stars.add(key(fabric, colour));
}

export function isStarred(fabric, colour) {
	return stars.has(key(fabric, colour));
}

// Star the pair, or take its star off. The server's list is the truth afterwards.
export async function toggleStar(fabric, colour) {
	const pairs = await post("sales_one.api.stock.set_stock_favourite", {
		fabric,
		colour: colour || "",
		starred: !isStarred(fabric, colour),
	});
	setStars(pairs);
	return isStarred(fabric, colour);
}
