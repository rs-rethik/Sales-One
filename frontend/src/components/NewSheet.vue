<template>
	<BottomSheet v-model="ui.newOpen" title="Create">
		<p v-if="ui.newContext" class="px-5 pb-1 text-sm text-ink-gray-6">
			For {{ ui.newContext.title }}
		</p>
		<ul class="grid grid-cols-2 gap-2.5 px-5 pb-5 pt-2">
			<li v-for="action in actions" :key="action.kind">
				<button
					type="button"
					class="flex h-full w-full flex-col items-start gap-2 rounded-card border border-outline-gray-1 bg-surface-base p-3.5 text-left transition-colors hover:bg-surface-gray-1 active:bg-surface-gray-2"
					@click="go(action)"
				>
					<span
						class="grid size-9 place-items-center rounded-field"
						:class="action.tone"
					>
						<LucideUserPlus v-if="action.kind === 'lead'" class="size-5" />
						<LucideHandshake v-else-if="action.kind === 'deal'" class="size-5" />
						<LucideFileText v-else-if="action.kind === 'quotation'" class="size-5" />
						<LucideCalendarClock
							v-else-if="action.kind === 'follow-up'"
							class="size-5"
						/>
						<LucideStickyNote v-else-if="action.kind === 'note'" class="size-5" />
						<LucideReceipt v-else class="size-5" />
					</span>
					<span class="flex flex-col">
						<span class="text-base font-medium text-ink-gray-9">{{
							action.label
						}}</span>
						<span class="text-sm text-ink-gray-6">{{ action.hint }}</span>
					</span>
				</button>
			</li>
		</ul>
	</BottomSheet>
</template>

<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import { boot } from "@/boot";
import { ui } from "@/ui";

const router = useRouter();
const can = (doctype) => boot.can_create?.[doctype] !== false;

const actions = computed(() =>
	[
		can("CRM Lead") && {
			kind: "lead",
			label: "Lead",
			hint: "Someone to follow up",
			route: "NewLead",
			tone: "bg-surface-blue-2 text-ink-blue-7",
		},
		can("CRM Deal") && {
			kind: "deal",
			label: "Deal",
			hint: "Business you expect",
			route: "NewDeal",
			tone: "bg-surface-green-2 text-ink-green-7",
		},
		can("Quotation") && {
			kind: "quotation",
			label: "Quotation",
			hint: "Items, price, stock",
			route: "NewQuotation",
			tone: "bg-surface-violet-2 text-ink-violet-7",
		},
		can("CRM Task") && {
			kind: "follow-up",
			label: "Follow-up",
			hint: "Task with a date",
			route: "NewFollowUp",
			tone: "bg-surface-cyan-2 text-ink-cyan-8",
		},
		can("FCRM Note") && {
			kind: "note",
			label: "Note",
			hint: "Type or record it",
			route: "NewNote",
			tone: "bg-surface-amber-2 text-ink-amber-8",
		},
		boot.has_hrms &&
			can("Expense Claim") && {
				kind: "expense",
				label: "Expense claim",
				hint: "Snap the bill",
				route: "NewExpense",
				tone: "bg-surface-red-2 text-ink-red-7",
			},
	].filter(Boolean)
);

function go(action) {
	const context = ui.newContext;
	ui.newOpen = false;
	router.push({
		name: action.route,
		query: context
			? { doctype: context.doctype, name: context.name, title: context.title }
			: {},
	});
}
</script>
