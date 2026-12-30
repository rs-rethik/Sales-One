<template>
	<div :class="inline ? 'inline-actions' : 'grid grid-cols-3 gap-2 px-5 pb-5 pt-2'">
		<a
			v-if="record.mobile_no"
			:href="`tel:${record.mobile_no}`"
			class="action"
			:class="primary === 'call' && 'action-primary'"
		>
			<LucidePhone class="size-5" /> Call
		</a>
		<span v-else class="action action-off" title="No phone number"
			><LucidePhone class="size-5" /> Call</span
		>
		<router-link
			v-if="record.chat && boot.has_inbox"
			:to="{ name: 'ChatThread', params: { name: record.chat } }"
			class="action"
		>
			<LucideMessageCircle class="size-5" /> Chat
		</router-link>
		<!-- no chat yet: start one, to the record's mobile, linked to the record -->
		<button v-else-if="boot.has_inbox" type="button" class="action" @click="startChat">
			<LucideMessageCirclePlus class="size-5" /> Chat
		</button>
		<span
			v-else
			class="action action-off"
			aria-disabled="true"
			title="You have no WhatsApp number"
			><LucideMessageCircle class="size-5" /> Chat</span
		>
		<button v-if="boot.has_mail" type="button" class="action" @click="startMail">
			<LucideMail class="size-5" /> Email
		</button>
		<span v-else class="action action-off" aria-disabled="true" title="You have no mailbox"
			><LucideMail class="size-5" /> Email</span
		>
		<router-link :to="{ name: 'VisitCheckIn', query: context }" class="action">
			<LucideMapPin class="size-5" /> Visit
		</router-link>
		<!-- a lead becomes a deal first -->
		<template v-if="isDeal && boot.can_create?.Quotation !== false">
			<span
				v-if="record.customer_disabled"
				class="action action-off"
				title="The customer is waiting for the office to enable it"
				><LucideFileText class="size-5" /> Quote</span
			>
			<router-link
				v-else
				:to="sellTo('quote')"
				class="action"
				:class="primary === 'quote' && 'action-primary'"
			>
				<LucideFileText class="size-5" /> Quote
			</router-link>
		</template>
		<template v-if="isDeal && boot.can_create?.['Sales Order'] !== false">
			<span
				v-if="record.customer_disabled"
				class="action action-off"
				title="The customer is waiting for the office to enable it"
				><LucideShoppingCart class="size-5" /> Order</span
			>
			<router-link
				v-else
				:to="sellTo('order')"
				class="action"
				:class="primary === 'order' && 'action-primary'"
			>
				<LucideShoppingCart class="size-5" /> Order
			</router-link>
		</template>
	</div>
</template>

<script setup>
// What can be done from a deal or lead: call, chat, email, visit, quote, order. Tiles in the phone's
// sheet; inline, a row of buttons at the head of the page on a tablet or laptop.
import { computed } from "vue";
import { boot } from "@/boot";
import { openCompose } from "@/ui";

const props = defineProps({
	record: { type: Object, required: true },
	inline: { type: Boolean, default: false },
});

const isDeal = computed(() => props.record.doctype === "CRM Deal");
const context = computed(() => ({
	doctype: props.record.doctype,
	name: props.record.name,
	title: props.record.title,
}));
const stageType = computed(
	() => props.record.stages.find((s) => s.name === props.record.status)?.type
);
const primary = computed(() => {
	if (!isDeal.value) return "call";
	return stageType.value === "Won" ? "order" : "quote";
});

// A quote or order for a deal goes to its ERPNext customer: a deal without one sets it up first.
// write first to the lead or deal's contact: the new chat or email is kept on this record
function startChat() {
	openCompose("whatsapp", { phone: props.record.mobile_no || "", record: context.value });
}

function startMail() {
	openCompose("email", { email: props.record.email || "", record: context.value });
}

function sellTo(kind) {
	const form = kind === "order" ? "NewOrder" : "NewQuotation";
	if (!props.record.customer && boot.customer_wizard)
		return {
			name: "DealCustomer",
			params: { name: props.record.name },
			query: { next: kind, title: props.record.title },
		};
	return { name: form, query: context.value };
}
</script>

<style scoped>
.action {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 0.125rem;
	border-radius: var(--radius-field);
	border: 1px solid var(--outline-gray-1);
	box-shadow: var(--shadow-card);
	transition: background-color var(--duration-fast) var(--ease-standard),
		transform var(--duration-fast) var(--ease-standard);
	background: var(--surface-base);
	padding: 0.4375rem 0.25rem;
	font-size: 0.8125rem;
	font-weight: 500;
	color: var(--ink-gray-8);
}
.action:hover {
	background: var(--surface-gray-1);
}
.action:active {
	transform: scale(0.97);
}
.action-primary {
	border-color: transparent;
	background: var(--surface-gray-10);
	color: var(--ink-base);
}
.action-primary:hover {
	background: var(--surface-gray-9);
}
.action-off {
	color: var(--ink-gray-4);
	cursor: not-allowed;
	box-shadow: none;
}
.action-off:active {
	transform: none;
}
.action-off:hover {
	background: var(--surface-base);
}

.inline-actions {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 0.5rem;
}
.inline-actions .action {
	flex-direction: row;
	gap: 0.375rem;
	height: 2.5rem;
	border-color: var(--outline-gray-3);
	border-radius: var(--radius-pill);
	box-shadow: none;
	padding: 0 0.875rem 0 0.75rem;
	font-size: 0.875rem;
}
.inline-actions .action :deep(svg) {
	width: 1rem;
	height: 1rem;
}
.inline-actions .action-primary {
	border-color: transparent;
	background: var(--brand);
	color: #fff;
}
.inline-actions .action-primary:hover {
	background: var(--surface-gray-9);
}
/* a row has no room for what can't be used */
.inline-actions .action-off {
	display: none;
}
</style>
