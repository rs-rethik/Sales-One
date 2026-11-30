import { dynaura } from "dynaura/vue";

// The app's short messages ("Saved", "That didn't work") show in the same pill as its notifications.
export const toast = {
	success: (title) => dynaura.success({ title, duration: 3000 }),
	error: (title) => dynaura.error({ title, duration: 5000 }),
};
