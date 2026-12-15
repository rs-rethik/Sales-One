import { post } from "@/utils/api";

// Log out from the account menu: the session ends, and the app goes back to its login.
export async function logOut() {
	try {
		await post("logout");
	} finally {
		window.location.href = "/sales/login";
	}
}
