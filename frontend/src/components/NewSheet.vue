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
import { useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import { ui } from "@/ui";
import { createActions } from "@/utils/create";

const router = useRouter();
const actions = createActions();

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
