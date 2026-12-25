<template>
	<!-- the deal's made-to-order lines: requested, waiting for the sales head's date -->
	<section class="panel flex flex-col gap-3 px-4 py-3">
		<div class="flex items-center gap-2">
			<LucideFactory class="size-5 shrink-0 text-ink-blue-8" />
			<h2 class="flex-1 text-base font-semibold text-ink-gray-9">Made to order</h2>
			<span
				v-if="pending"
				class="rounded-full bg-surface-amber-2 px-2.5 py-0.5 text-sm font-medium text-ink-amber-8"
				>MTO date pending</span
			>
		</div>
		<ul class="flex flex-col gap-2">
			<li
				v-for="(row, index) in rows"
				:key="row.name || index"
				class="flex items-start justify-between gap-3 text-sm"
			>
				<span class="min-w-0 text-ink-gray-7">
					<strong class="font-semibold text-ink-gray-9">{{ fabricName(row) }}</strong>
					·
					<span class="whitespace-nowrap">{{
						quantity(row.quantity, unitLabel(row.uom))
					}}</span>
				</span>
				<span
					class="shrink-0 text-right"
					:class="row.delivery_date ? 'text-ink-green-8' : 'text-ink-gray-6'"
				>
					{{ lineState(row) }}
				</span>
			</li>
		</ul>
		<p v-if="mto.delivery_wanted_by" class="text-sm text-ink-gray-6">
			Customer wants delivery by {{ dayjs(mto.delivery_wanted_by).format("D MMM YYYY") }}
		</p>
		<p
			v-if="mto.waits_for_customer"
			class="rounded-field bg-surface-gray-2 px-3 py-2 text-sm text-ink-gray-7"
		>
			The MTO request goes to the Sales Head when the customer is set up.
		</p>
		<template v-else-if="mto.lines.length">
			<p class="text-sm text-ink-gray-6">The MTO request was not sent yet.</p>
			<Button v-if="canSend" size="lg" class="btn-lg" :loading="sending" @click="send">
				Send MTO request
			</Button>
			<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
		</template>
	</section>
</template>

<script setup>
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import { errorText, post } from "@/utils/api";
import { quantity } from "@/utils/format";
import { fabricName, unitLabel } from "@/utils/quickDeal";
import { toast } from "@/utils/toast";

// On the deal page: the made-to-order lines (deal_mto.of_deal). The sales head gives the delivery
// date; until then the deal reads "MTO date pending".
const props = defineProps({
	deal: { type: String, required: true },
	mto: { type: Object, required: true },
	canSend: { type: Boolean, default: false },
});
const emit = defineEmits(["sent"]);

const sending = ref(false);
const error = ref("");

const rows = computed(() => (props.mto.requests.length ? props.mto.requests : props.mto.lines));
const pending = computed(() => rows.value.some((row) => !row.delivery_date));

function lineState(row) {
	if (row.delivery_date) return `Delivery by ${dayjs(row.delivery_date).format("D MMM")}`;
	if (row.status === "Sent Back") return "Sent back";
	if (row.name) return "Requested";
	return props.mto.waits_for_customer ? "Waiting" : "Not sent";
}

async function send() {
	sending.value = true;
	error.value = "";
	try {
		await post("sales_one.api.deal_capture.request_deal_mto", { deal: props.deal });
		toast.success("MTO request saved");
		emit("sent");
	} catch (e) {
		error.value = errorText(e, "The MTO request couldn't be sent. Try again.");
	} finally {
		sending.value = false;
	}
}
</script>
