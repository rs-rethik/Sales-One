<template>
	<SectionCard v-if="contact || addresses.length" title="Contact and address">
		<div v-if="contact" class="flex items-center gap-3 px-4 pb-4 pt-1">
			<InitialsAvatar :name="contact.name" />
			<div class="flex min-w-0 flex-1 flex-col">
				<span class="truncate text-base font-semibold text-ink-gray-9">{{
					contact.name
				}}</span>
				<span v-if="contact.phone" class="text-sm tabular-nums text-ink-gray-7">{{
					shownPhone(contact.phone)
				}}</span>
				<span
					v-if="contact.email"
					class="truncate text-sm text-ink-gray-6"
					:title="contact.email"
					>{{ contact.email }}</span
				>
			</div>
			<a
				v-if="contact.phone"
				:href="dial(contact.phone)"
				class="round bg-brand text-white hover:opacity-90"
				:aria-label="`Call ${contact.name}`"
				title="Call"
			>
				<LucidePhone class="size-4" />
			</a>
			<a
				v-if="contact.email"
				:href="`mailto:${contact.email}`"
				class="round bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3"
				:aria-label="`Email ${contact.name}`"
				title="Email"
			>
				<LucideMail class="size-4" />
			</a>
		</div>

		<div
			v-for="place in addresses"
			:key="place.label"
			class="flex items-start gap-3 border-t border-outline-gray-1 px-4 py-4"
		>
			<span
				class="grid size-10 shrink-0 place-items-center rounded-full bg-surface-gray-2 text-ink-gray-7"
				aria-hidden="true"
			>
				<LucideTruck v-if="place.delivery" class="size-[18px]" />
				<LucideReceiptText v-else class="size-[18px]" />
			</span>
			<div class="flex min-w-0 flex-1 flex-col gap-2">
				<div class="flex items-start gap-1">
					<h3 class="min-w-0 flex-1 pt-1.5 text-sm font-medium text-ink-gray-6">
						{{ place.label }}
					</h3>
					<button
						type="button"
						class="small-round"
						:aria-label="`Copy the ${place.label.toLowerCase()}`"
						title="Copy"
						@click="copy(textOf(place), 'Address copied')"
					>
						<LucideCopy class="size-4" />
					</button>
					<a
						:href="mapOf(place)"
						target="_blank"
						rel="noopener noreferrer"
						class="small-round"
						:aria-label="`Open the ${place.label.toLowerCase()} in Google Maps`"
						title="Open in Google Maps"
					>
						<LucideMapPin class="size-4" />
					</a>
				</div>
				<address
					class="text-base not-italic leading-relaxed text-ink-gray-9 [overflow-wrap:anywhere]"
				>
					<span v-for="(line, index) in place.lines" :key="index" class="block">{{
						line
					}}</span>
				</address>
				<div
					v-if="place.phone || place.email"
					class="flex flex-wrap gap-x-4 gap-y-1 text-sm text-ink-gray-7"
				>
					<a
						v-if="place.phone"
						:href="dial(place.phone)"
						class="link tabular-nums"
						:aria-label="`Call ${shownPhone(place.phone)}`"
					>
						<LucidePhone class="size-3.5 shrink-0" aria-hidden="true" />
						{{ shownPhone(place.phone) }}
					</a>
					<a v-if="place.email" :href="`mailto:${place.email}`" class="link">
						<LucideMail class="size-3.5 shrink-0" aria-hidden="true" />
						<span class="min-w-0 [overflow-wrap:anywhere]">{{ place.email }}</span>
					</a>
				</div>
				<button
					v-if="place.gstin"
					type="button"
					class="flex items-center gap-1.5 self-start rounded-control bg-surface-gray-2 px-2 py-1 text-sm text-ink-gray-8 hover:bg-surface-gray-3"
					:aria-label="`Copy GSTIN ${place.gstin}`"
					title="Copy GSTIN"
					@click="copy(place.gstin, 'GSTIN copied')"
				>
					<span class="text-ink-gray-6">GSTIN</span>
					<span class="font-medium tracking-wide">{{ place.gstin }}</span>
					<LucideCopy class="size-3.5 text-ink-gray-5" aria-hidden="true" />
				</button>
			</div>
		</div>
	</SectionCard>
</template>

<script setup>
// Who to call about a sales order and where it goes (sales_one/order_details.py). One address when it is
// billed and delivered to the same place; a phone or email shows once.
import { computed } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import SectionCard from "@/components/SectionCard.vue";
import { toast } from "@/utils/toast";

const props = defineProps({ details: { type: Object, required: true } });

// an Indian mobile, however it was typed: "919876543210", "98765 43210", "+91-98765..."
function indian(text) {
	const digits = text.replace(/\D/g, "").replace(/^0+/, "");
	const own = digits.length === 12 && digits.startsWith("91") ? digits.slice(2) : digits;
	return /^[6-9]\d{9}$/.test(own) ? own : "";
}
function shownPhone(text) {
	const own = indian(text);
	return own ? `+91 ${own.slice(0, 5)} ${own.slice(5)}` : text;
}
// a field can hold two numbers, "98765 43210 / 98765 43211": the first is dialled
function dial(text) {
	const own = indian(text);
	return `tel:${own ? `+91${own}` : text.split(/[/,;]/)[0].replace(/[^\d+]/g, "")}`;
}
const samePhone = (one, other) => Boolean(one && other) && dial(one) === dial(other);
const sameText = (one, other) => (one || "").toLowerCase() === (other || "").toLowerCase();

const contact = computed(() => {
	const { contact_display: name, contact_mobile: phone, contact_email: email } = props.details;
	return name || phone ? { name: name || "Contact", phone, email } : null;
});

const addresses = computed(() => {
	const { billing_address: billing, delivery_address: delivery } = props.details;
	const one = billing && JSON.stringify(billing) === JSON.stringify(delivery);
	const places = one
		? [{ label: "Billing and delivery address", delivery: true, ...billing }]
		: [
				delivery && { label: "Delivery address", delivery: true, ...delivery },
				billing && { label: "Billing address", ...billing },
		  ].filter(Boolean);
	return places.map((place, index) => {
		const above = [contact.value, ...places.slice(0, index)].filter(Boolean);
		return {
			...place,
			phone: above.some((row) => samePhone(row.phone, place.phone)) ? "" : place.phone,
			email: above.some((row) => sameText(row.email, place.email)) ? "" : place.email,
		};
	});
});

const textOf = (place) => place.lines.join("\n");
const mapOf = (place) =>
	`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
		place.lines.join(", ")
	)}`;

async function copy(text, done) {
	try {
		await navigator.clipboard.writeText(text);
		toast.success(done);
	} catch {
		toast.error("Copying isn't available on this device.");
	}
}
</script>

<style scoped>
.round {
	display: grid;
	place-items: center;
	width: 2.5rem;
	height: 2.5rem;
	flex-shrink: 0;
	border-radius: 9999px;
	transition: background-color 0.15s ease, opacity 0.15s ease;
}
.small-round {
	display: grid;
	place-items: center;
	width: 2rem;
	height: 2rem;
	flex-shrink: 0;
	border-radius: 9999px;
	color: var(--ink-gray-6);
}
.small-round:hover {
	background: var(--surface-gray-2);
	color: var(--ink-gray-9);
}
.link {
	display: inline-flex;
	min-width: 0;
	align-items: center;
	gap: 0.375rem;
}
.link:hover {
	text-decoration: underline;
}
</style>
