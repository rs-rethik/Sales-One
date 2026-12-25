// Stock as a customer sees it. A customer is not told the exact stock of a big lot: 1,000 and more
// reads "1000+", 500 to 999 "500+", and less than 500 is exact. The Sales Person always sees exact.
import dayjs from "dayjs";
import { quantity } from "@/utils/format";

// With a unit, it is written after the figure: "1000+ kg available".
export function customerQuantity(available, uom = "") {
	const amount = Number(available) || 0;
	const unit = uom ? ` ${uom}` : "";
	if (amount <= 0) return "out of stock";
	if (amount >= 1000) return `1000+${unit} available`;
	if (amount >= 500) return `500+${unit} available`;
	return `${quantity(amount, uom)} available`;
}

export function shareTitle(now = dayjs()) {
	return `Pranera stock, ${now.format("D MMM h:mm a")}`;
}

// The message for the fabrics and their colour rows, ready to send.
// groups: [{ fabric, uom, rows }]
export function shareText(groups, now = dayjs()) {
	return [
		shareTitle(now),
		...groups.flatMap((group) => [
			`${group.fabric} (${group.uom})`,
			...group.rows.map(
				(row) => `${row.colour || "No colour"}: ${customerQuantity(row.available)}`
			),
		]),
		"Stock changes daily. Please confirm before ordering.",
	].join("\n");
}
