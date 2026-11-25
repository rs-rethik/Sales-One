<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody title="New deal" subtitle="Business you expect to win" back="Back" width="sm">
			<ExistingRecord
				v-if="found"
				:found="found"
				@deal="useOrganization(found.organization)"
			/>
			<FormField v-slot="{ id }" label="Organisation">
				<div
					v-if="organization"
					class="flex items-center gap-3 rounded-xl border border-outline-gray-2 bg-surface-base px-3 py-2"
				>
					<InitialsAvatar :name="organization.title" size="sm" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base text-ink-gray-9">{{
							organization.title
						}}</span>
						<span class="text-sm text-ink-gray-6">{{
							organization.name ? "In the CRM" : "New organisation"
						}}</span>
					</span>
					<button
						type="button"
						class="rounded-lg px-2 py-1 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2"
						@click="organization = null"
					>
						Change
					</button>
				</div>
				<template v-else>
					<input
						:id="id"
						v-model="text"
						type="search"
						class="field"
						placeholder="Search or type a new name"
						autocomplete="off"
					/>
					<ul v-if="text.trim()" class="panel flex flex-col">
						<li v-for="row in rows" :key="row.name">
							<button
								type="button"
								class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left first:border-t-0 hover:bg-surface-gray-1"
								@click="
									organization = { name: row.name, title: row.organization_name }
								"
							>
								<InitialsAvatar :name="row.organization_name" size="sm" />
								<span class="min-w-0 flex-1 truncate text-base text-ink-gray-9">{{
									row.organization_name
								}}</span>
								<span class="shrink-0 text-sm text-ink-gray-5">{{
									row.territory
								}}</span>
							</button>
						</li>
						<li v-if="!exact">
							<button
								type="button"
								class="flex w-full items-center gap-3 border-t border-outline-gray-1 px-3 py-2.5 text-left text-base font-medium text-brand-ink hover:bg-surface-gray-1"
								:class="!rows.length && 'border-t-0'"
								@click="organization = { name: '', title: text.trim() }"
							>
								<LucidePlus class="size-4" /> New organisation “{{ text.trim() }}”
							</button>
						</li>
					</ul>
				</template>
			</FormField>
			<FormField v-slot="{ id }" label="Contact name">
				<input
					:id="id"
					v-model="form.first_name"
					type="text"
					class="field"
					placeholder="Senthil Kumar"
				/>
			</FormField>
			<FormField v-slot="{ id }" label="Contact mobile">
				<input
					:id="id"
					v-model="form.mobile_no"
					type="tel"
					inputmode="tel"
					autocomplete="off"
					class="field tabular-nums"
					placeholder="98430 12345"
				/>
			</FormField>
			<div class="grid grid-cols-2 gap-3">
				<FormField v-slot="{ id }" label="Expected value (₹)">
					<input
						:id="id"
						v-model="form.expected_deal_value"
						type="number"
						min="0"
						inputmode="decimal"
						class="field tabular-nums"
						placeholder="0"
					/>
				</FormField>
				<FormField v-slot="{ id }" label="Expected closing">
					<input
						:id="id"
						v-model="form.expected_closure_date"
						type="date"
						:min="today"
						class="field"
					/>
				</FormField>
			</div>
		</PageBody>
		<FormFooter
			label="Save deal"
			note="The deal starts at the first stage and is yours."
			:error="error"
			:loading="saving"
			:disabled="!organization"
			@submit="save"
		/>
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { computed, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import ExistingRecord from "@/components/ExistingRecord.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import { refreshCounts } from "@/ui";
import { errorText, get, post } from "@/utils/api";

const route = useRoute();
const router = useRouter();
const today = dayjs().format("YYYY-MM-DD");
const organization = ref(null);
const text = ref("");
const rows = ref([]);
const form = reactive({
	first_name: "",
	mobile_no: route.query.mobile || "",
	expected_deal_value: "",
	expected_closure_date: "",
});
const found = ref(null);
const saving = ref(false);
const error = ref("");
let timer = null;

const exact = computed(() =>
	rows.value.some((r) => r.organization_name.toLowerCase() === text.value.trim().toLowerCase())
);

watch(text, (value) => {
	clearTimeout(timer);
	if (!value.trim()) {
		rows.value = [];
		return;
	}
	timer = setTimeout(async () => {
		try {
			rows.value = await get("sales_one.api.create.search_organizations", {
				text: value.trim(),
			});
		} catch {
			rows.value = [];
		}
	}, 250);
});

function useOrganization(name) {
	found.value = null;
	organization.value = { name, title: name };
}

async function save() {
	saving.value = true;
	error.value = "";
	found.value = null;
	try {
		const result = await post("sales_one.api.create.create_deal", {
			values: {
				...form,
				organization: organization.value.name,
				organization_name: organization.value.name ? "" : organization.value.title,
			},
		});
		if (result.existing) {
			found.value = result.existing;
			return;
		}
		refreshCounts();
		router.replace({ name: "Deal", params: { name: result.name } });
	} catch (e) {
		error.value = errorText(e, "The deal couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

if (route.query.organization) useOrganization(route.query.organization);
</script>
