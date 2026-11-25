import { reactive } from "vue";
import { boot } from "@/boot";
import { get, post } from "@/utils/api";

// Today's check-in state, shared by the screens. Starts from the page's boot data.
export const attendance = reactive({ ...(boot.attendance || { state: "not_started" }) });

function apply(state) {
	for (const key of Object.keys(attendance)) delete attendance[key];
	Object.assign(attendance, state);
	return attendance;
}

export async function refresh() {
	return apply(await get("sales_one.api.attendance.get_status"));
}

export async function startDay(values) {
	return apply(await post("sales_one.api.attendance.check_in", values));
}

export async function endDay(values) {
	return apply(await post("sales_one.api.attendance.check_out", values));
}

export async function setStatus(status) {
	return apply(await post("sales_one.api.attendance.set_status", { status }));
}
