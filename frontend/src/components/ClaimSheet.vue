<template>
	<BottomSheet v-model="open" :title="title" :subtitle="subtitle">
		<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<div v-if="!claim && !error" class="flex flex-col gap-2" aria-busy="true">
				<div class="h-14 animate-pulse rounded-field bg-surface-gray-2" />
				<div class="h-14 animate-pulse rounded-field bg-surface-gray-2" />
			</div>
			<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>

			<template v-else>
				<div class="flex items-center gap-2">
					<span
						class="rounded-full px-2 py-0.5 text-xs font-medium"
						:class="claimTone(claim)"
						>{{ claimLabel(claim) }}</span
					>
					<span class="min-w-0 flex-1 truncate text-sm text-ink-gray-6">{{
						claim.expense_approver
							? `Approver: ${claim.expense_approver}`
							: "No approver set in HR"
					}}</span>
				</div>

				<ul class="panel flex flex-col">
					<li
						v-for="(bill, index) in claim.bills"
						:key="index"
						class="flex items-start gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
					>
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-ink-gray-9">{{
								bill.expense_type
							}}</span>
							<span class="text-sm text-ink-gray-6">{{
								[dayjs(bill.expense_date).format("D MMM"), plain(bill.description)]
									.filter(Boolean)
									.join(" · ")
							}}</span>
						</span>
						<span class="flex shrink-0 flex-col items-end">
							<span class="text-base tabular-nums text-ink-gray-9">{{
								rupees(bill.amount)
							}}</span>
							<span
								v-if="
									claim.docstatus === 1 && bill.sanctioned_amount !== bill.amount
								"
								class="text-sm tabular-nums text-ink-gray-6"
								>{{ rupees(bill.sanctioned_amount) }} allowed</span
							>
						</span>
					</li>
				</ul>

				<div v-if="claim.photos.length" class="flex flex-col gap-2">
					<h3 class="text-sm font-semibold text-ink-gray-8">Bill photos</h3>
					<div class="flex flex-wrap gap-2">
						<button
							v-for="(photo, index) in claim.photos"
							:key="photo"
							type="button"
							class="size-16 overflow-hidden rounded-field bg-surface-gray-2"
							:aria-label="`Bill photo ${index + 1}`"
							@click="showPhoto(photo, `Bill photo ${index + 1}`)"
						>
							<img :src="photo" alt="" class="size-full object-cover" />
						</button>
					</div>
				</div>
			</template>
		</div>
	</BottomSheet>
</template>

<script setup>
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import { showPhoto } from "@/ui";
import { errorText, get } from "@/utils/api";
import { claimLabel, claimTone } from "@/utils/claims";
import { rupees } from "@/utils/format";

// v-model: open. One expense claim with its bills and bill photos (Me, My claims).
const open = defineModel({ type: Boolean, default: false });
const props = defineProps({ name: { type: String, default: "" } });

const claim = ref(null);
const error = ref("");

const title = computed(() => (claim.value ? rupees(claim.value.total_claimed_amount) : "Claim"));
const subtitle = computed(() =>
	claim.value
		? `${props.name} · ${dayjs(claim.value.posting_date).format("D MMM YYYY")}`
		: props.name
);
// HR keeps the note as rich text
const plain = (html) => new DOMParser().parseFromString(html || "", "text/html").body.textContent;

watch(open, async (value) => {
	if (!value || !props.name) return;
	claim.value = null;
	error.value = "";
	try {
		claim.value = await get("sales_one.api.me.get_claim", { name: props.name });
	} catch (e) {
		error.value = errorText(e, "This claim couldn't be opened. Try again.");
	}
});
</script>
