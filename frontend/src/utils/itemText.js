// How an item is told apart wherever a lead, deal, quotation or order lists it: its commercial name, then
// its item code, then its description. An item with no description of its own shows its item name there.
const clean = (text) => String(text || "").trim();

export function itemTexts(item) {
	const code = clean(item.item_code);
	const full = clean(item.item_name) || clean(item.product_name);
	const name = clean(item.commercial_name) || clean(item.fabric) || full || code;
	const description = clean(item.description) || full;
	return {
		name,
		code: code === name ? "" : code,
		description: [name, code].includes(description) ? "" : description,
	};
}
