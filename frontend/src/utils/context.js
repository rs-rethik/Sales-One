// The record a form was opened from (the ＋ sheet or a deal's actions pass it in the URL).
export function contextFrom(route) {
	const { doctype, name, title } = route.query;
	return doctype && name ? { doctype, name, title: title || name } : null;
}
