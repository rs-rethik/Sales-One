import { forgetDevice } from "@/notifications";
import { post } from "@/utils/api";

// Log out from the account menu or the phone's menu drawer: this phone stops getting notifications,
// then the session ends.
export async function logOut() {
	try {
		await forgetDevice();
		await post("logout");
	} finally {
		window.location.href = "/sales/login";
	}
}
