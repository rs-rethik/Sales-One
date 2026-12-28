<template>
	<!-- a note while it is fresh: typed or said, for a customer, lead or deal, or for nobody yet -->
	<section class="panel flex flex-col gap-3 p-4">
		<div class="flex items-center gap-2">
			<h2 class="flex-1 text-base font-semibold text-ink-gray-9">Notes</h2>
			<router-link
				:to="{ name: 'Notes' }"
				class="tap rounded-control px-2 py-1 text-sm font-medium text-brand-ink"
				>My notes</router-link
			>
		</div>
		<div v-if="canCreate" class="grid gap-2.5" :class="canRecord && 'grid-cols-2'">
			<router-link :to="{ name: 'NewNote' }" class="note-btn">
				<LucidePencil class="size-4" /> Write
			</router-link>
			<router-link
				v-if="canRecord"
				:to="{ name: 'NewNote', query: { record: 1 } }"
				class="note-btn"
			>
				<LucideMic class="size-4" /> Record
			</router-link>
		</div>
	</section>
</template>

<script setup>
import { boot } from "@/boot";
import { canRecord } from "@/utils/recorder";

const canCreate = boot.can_create?.["FCRM Note"] !== false;
</script>

<style scoped>
.note-btn {
	display: flex;
	align-items: center;
	justify-content: center;
	gap: 0.5rem;
	min-height: var(--tap-min);
	border-radius: var(--radius-field);
	background: var(--brand-soft);
	padding: 0.625rem 0.875rem;
	font-size: 0.9375rem;
	font-weight: 500;
	color: var(--brand-ink);
}
.note-btn:active {
	opacity: 0.8;
}
</style>
