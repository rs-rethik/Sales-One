<template>
	<Dialog v-model="open" :options="{ size: 'lg' }">
		<template #body>
			<div class="flex flex-col gap-4 p-5">
				<div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
					<div class="h-6 w-2/3 animate-pulse rounded bg-surface-gray-2" />
					<div class="h-4 w-1/3 animate-pulse rounded bg-surface-gray-2" />
					<div class="h-20 animate-pulse rounded-field bg-surface-gray-2" />
					<div class="h-28 animate-pulse rounded-field bg-surface-gray-2" />
				</div>
				<p v-else-if="error" role="alert" class="text-base text-ink-red-7">{{ error }}</p>
				<template v-else-if="item">
					<header class="flex items-start gap-3">
						<ItemThumb :image="item.image" />
						<div class="flex min-w-0 flex-1 flex-col gap-0.5">
							<h2 class="text-lg font-semibold leading-snug text-ink-gray-9">
								{{ item.item_name || item.name }}
							</h2>
							<p class="text-sm text-ink-gray-6 [overflow-wrap:anywhere]">
								{{ item.name }} · {{ item.item_group }}
							</p>
						</div>
						<Button
							variant="ghost"
							class="tap shrink-0"
							aria-label="Close"
							@click="open = false"
						>
							<template #icon><LucideX class="size-4" /></template>
						</Button>
					</header>

					<div class="grid grid-cols-2 gap-2.5">
						<div class="rounded-card bg-surface-green-1 px-3.5 py-3">
							<p class="text-sm font-medium text-ink-green-8">Available</p>
							<p
								class="text-2xl font-semibold leading-tight tabular-nums tracking-tight text-ink-gray-9"
							>
								{{ quantity(item.available) }}
							</p>
							<p class="text-sm text-ink-gray-6">{{ item.stock_uom }}</p>
						</div>
						<div class="rounded-card bg-surface-gray-2 px-3.5 py-3">
							<p class="text-sm font-medium text-ink-gray-7">In stock</p>
							<p
								class="text-2xl font-semibold leading-tight tabular-nums tracking-tight text-ink-gray-9"
							>
								{{ quantity(item.in_stock) }}
							</p>
							<p class="text-sm text-ink-gray-6">
								<template v-if="item.reserved"
									>{{ quantity(item.reserved) }} held for orders</template
								>
								<template v-else>{{ item.stock_uom }}</template>
							</p>
						</div>
					</div>

					<section class="flex flex-col gap-2">
						<h3 class="text-sm font-semibold text-ink-gray-8">
							By warehouse
							<span class="font-normal text-ink-gray-5">{{
								item.warehouses.length || ""
							}}</span>
						</h3>
						<ul v-if="item.warehouses.length" class="flex flex-col gap-1.5">
							<li
								v-for="row in item.warehouses"
								:key="row.warehouse"
								class="rounded-field bg-surface-gray-2"
							>
								<component
									:is="item.has_batch_no ? 'button' : 'div'"
									:type="item.has_batch_no ? 'button' : undefined"
									class="flex w-full items-center gap-3 px-3 py-2.5 text-left"
									:class="
										item.has_batch_no &&
										'rounded-field hover:bg-surface-gray-3'
									"
									:aria-expanded="
										item.has_batch_no ? expanded === row.warehouse : undefined
									"
									@click="item.has_batch_no && toggle(row.warehouse)"
								>
									<div class="flex min-w-0 flex-1 flex-col">
										<span class="truncate text-base text-ink-gray-9">{{
											row.warehouse_name || row.warehouse
										}}</span>
										<span class="text-sm text-ink-gray-6">
											{{ quantity(row.in_stock) }} in stock<template
												v-if="row.reserved"
											>
												· {{ quantity(row.reserved) }} held</template
											>
										</span>
									</div>
									<span class="flex w-24 shrink-0 flex-col items-end text-right">
										<span
											class="text-base font-semibold tabular-nums"
											:class="
												row.available
													? 'text-ink-gray-9'
													: 'text-ink-gray-5'
											"
											>{{ quantity(row.available) }}</span
										>
										<span class="text-sm text-ink-gray-6">available</span>
									</span>
									<span class="flex w-4 shrink-0 justify-center">
										<LucideChevronDown
											v-if="item.has_batch_no"
											class="size-4 text-ink-gray-5 transition-transform"
											:class="expanded === row.warehouse && 'rotate-180'"
										/>
									</span>
								</component>
								<BatchList
									v-if="expanded === row.warehouse"
									:item-code="item.name"
									:warehouse="row.warehouse"
								/>
							</li>
						</ul>
						<p v-else class="text-base text-ink-gray-6">
							No stock of this item in any warehouse.
						</p>
					</section>
					<p
						v-if="item.has_batch_no && item.warehouses.length"
						class="text-sm text-ink-gray-5"
					>
						Tap a warehouse to see its batches.
					</p>
				</template>
			</div>
		</template>
	</Dialog>
</template>

<script setup>
import { Button, Dialog } from "frappe-ui";
import { computed, ref, watch } from "vue";
import BatchList from "@/components/BatchList.vue";
import ItemThumb from "@/components/ItemThumb.vue";
import { errorText, get } from "@/utils/api";
import { quantity } from "@/utils/format";

// v-model holds the item code to show, or null.
const itemCode = defineModel({ type: String, default: null });

const item = ref(null);
const loading = ref(false);
const error = ref("");
const expanded = ref(null);

const open = computed({
	get: () => !!itemCode.value,
	set: (value) => !value && (itemCode.value = null),
});

function toggle(warehouse) {
	expanded.value = expanded.value === warehouse ? null : warehouse;
}

watch(
	itemCode,
	async (code) => {
		if (!code) return;
		loading.value = true;
		error.value = "";
		item.value = null;
		expanded.value = null;
		try {
			item.value = await get("sales_one.api.stock.get_item_stock", { item_code: code });
		} catch (e) {
			error.value = errorText(e, "The stock of this item couldn't be loaded. Try again.");
		} finally {
			loading.value = false;
		}
	},
	{ immediate: true }
);
</script>
