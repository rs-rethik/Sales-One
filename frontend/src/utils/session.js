import { post } from "@/utils/api";
import { forgetKept } from "@/utils/kept";

// Log out from the account menu: the session ends and what the screens kept is dropped.
export async function logOut() {
	try {
		await post("logout");
	} finally {
		forgetKept();
		window.location.href = "/sales/login";
	}
}
