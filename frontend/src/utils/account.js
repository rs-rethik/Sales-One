import { useTheme } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";
import { logOut } from "@/utils/session";

// The menu under the user's picture, in the phone's header and the laptop's top bar.
export function useAccountMenu() {
	const { currentTheme, toggleTheme } = useTheme();
	const router = useRouter();
	return computed(() => [
		{
			label: "Profile",
			icon: "lucide-user",
			onClick: () => router.push({ name: "Profile" }),
		},
		// the phone's tab bar has no room for it
		{
			label: "Reports",
			icon: "lucide-table-2",
			onClick: () => router.push({ name: "Reports" }),
		},
		{
			label: currentTheme.value === "dark" ? "Light mode" : "Dark mode",
			icon: currentTheme.value === "dark" ? "lucide-sun" : "lucide-moon",
			onClick: toggleTheme,
		},
		{ label: "Log out", icon: "lucide-log-out", onClick: logOut },
	]);
}
