// Where a check-in or check-out was made: { latitude, longitude, accuracy } from the phone's GPS.

/** Google Maps at the spot. It opens on the manager's own phone; nothing is sent from Sales One. */
export function mapUrl(place) {
	if (!place) return "";
	return `https://www.google.com/maps/search/?api=1&query=${place.latitude},${place.longitude}`;
}

/** How sure the phone was: "±25 m", "±1.2 km", or "" when it didn't say. */
export function accuracyText(place) {
	const metres = Number(place?.accuracy);
	if (!metres) return "";
	return metres >= 1000 ? `±${(metres / 1000).toFixed(1)} km` : `±${Math.round(metres)} m`;
}
