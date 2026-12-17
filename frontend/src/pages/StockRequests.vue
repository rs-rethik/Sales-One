<template>
	<PageBody
		title="My requests"
		subtitle="MTO requests and enquiries you logged from Stock"
		back="Stock"
		:back-to="{ name: 'Stock' }"
		width="md"
	>
		<div v-if="loading && !lists" class="flex flex-col gap-2" aria-busy="true">
			<div
				v-for="n in 4"
				:key="n"
				class="h-14 animate-pulse rounded-field bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load()">Try again</Button>
		</div>
		<p
			v-else-if="!lists.mto.length && !lists.enquiries.length"
			class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
		>
			Nothing yet. On the Stock page, tap a colour, then “Log enquiry” or “MTO request”.
		</p>

		<template v-else>
			<section v-if="lists.mto.length" class="panel flex flex-col overflow-hidden">
				<h2 class="px-4 py-3 text-base font-semibold text-ink-gray-9">MTO requests</h2>
				<StockRequestRow v-for="row in lists.mto" :key="row.name" :row="row" />
			</section>
			<section v-if="lists.enquiries.length" class="panel flex flex-col overflow-hidden">
				<header class="flex items-baseline justify-between gap-3 px-4 py-3">
					<h2 class="text-base font-semibold text-ink-gray-9">Enquiries</h2>
					<span class="text-xs text-ink-gray-6">Tap an open one to close it</span>
				</header>
				<StockRequestRow
					v-for="row in lists.enquiries"
					:key="row.name"
					:row="row"
					:tappable="row.status === 'Open'"
					@click="row.status === 'Open' && (closing = row)"
				/>
			</section>
		</template>

		<BottomSheet v-model="sheet" title="Close enquiry" :subtitle="closingTitle">
			<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
				<Button
					variant="solid"
					size="lg"
					class="btn-round"
					:loading="saving === 'Supplied'"
					@click="close('Supplied')"
				>
					Supplied
				</Button>
				<div class="flex flex-col gap-2 border-t border-outline-gray-1 pt-4">
					<span class="text-sm font-medium text-ink-gray-8">Lost: why?</span>
					<ChoicePills v-model="reason" :options="lists?.lost_reasons || []" />
					<Button
						size="lg"
						class="btn-round"
						:disabled="!reason"
						:loading="saving === 'Lost'"
						@click="close('Lost')"
					>
						Close as lost
					</Button>
				</div>
			</div>
		</BottomSheet>
	</PageBody>
</template>

<script setup>
// The Sales Person's own made-to-order requests and enquiries. An open enquiry closes here: as
// supplied, or as lost with the reason, so the team sees why sales are lost.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import PageBody from "@/components/PageBody.vue";
import StockRequestRow from "@/components/StockRequestRow.vue";
import { errorText, get, post } from "@/utils/api";
import { quantity } from "@/utils/format";
import { toast } from "@/utils/toast";

const lists = ref(null);
const loading = ref(false);
const error = ref("");
// the open enquiry being closed
const closing = ref(null);
const reason = ref("");
const saving = ref("");
// a reason picked for one enquiry must not carry over to the next
watch(closing, () => (reason.value = ""));

const sheet = computed({
	get: () => !!closing.value,
	set: (value) => !value && (closing.value = null),
});
const closingTitle = computed(() => {
	const row = closing.value;
	if (!row) return "";
	return `${row.fabric} · ${row.colour || "No colour"} · ${quantity(row.quantity, row.uom)}`;
});

async function load() {
	loading.value = true;
	error.value = "";
	try {
		lists.value = await get("sales_one.api.stock.get_stock_requests");
	} catch (e) {
		error.value = errorText(e, "Your requests couldn't be loaded. Check your connection.");
	} finally {
		loading.value = false;
	}
}

async function close(status) {
	saving.value = status;
	try {
		await post("sales_one.api.stock.close_stock_enquiry", {
			name: closing.value.name,
			status,
			lost_reason: status === "Lost" ? reason.value : null,
		});
		closing.value = null;
		reason.value = "";
		toast.success(status === "Lost" ? "Closed as lost" : "Closed as supplied");
		await load();
	} catch (e) {
		toast.error(errorText(e, "The enquiry couldn't be closed. Try again."));
	} finally {
		saving.value = "";
	}
}

load();
</script>
