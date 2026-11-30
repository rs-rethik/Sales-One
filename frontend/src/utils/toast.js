import { dynaura } from "dynaura/vue";

// The app's short messages show in the same pill as its notifications. A success stays a one-line pill
// (a long title ends in "…", theme.css); an error may add a description, which the pill opens up to
// show, wrapped, so the reason can be read.
export const toast = {
	success: (title) => dynaura.success({ title, duration: 3000 }),
	error: (title, description) => dynaura.error({ title, description, duration: 5000 }),
};
