<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Edit sales order"
			:subtitle="order ? `${order.name} · ${order.customer_name}` : name"
			back="Back"
			:back-to="orderPage"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div v-if="loading" class="flex flex-col gap-4" aria-busy="true">
				<div
					v-for="row in 4"
					:key="row"
					class="h-14 animate-pulse rounded-card bg-surface-gray-2"
				/>
			</div>
			<div v-else-if="!order" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ loadError }}</p>
				<Button @click="load">Try again</Button>
			</div>
			<div v-else class="form-page">
				<div class="form-columns">
					<div>
						<FormCard>
							<div class="flex min-h-6 items-center justify-between gap-3">
								<h2 class="text-base font-semibold text-ink-gray-9">
									Items
									<span class="font-normal text-ink-gray-5">{{
										lines.length
									}}</span>
								</h2>
								<Button v-if="!order.deal" class="-my-1" @click="picking = true">
									<template #prefix><LucidePlus class="size-4" /></template>
									Add items
								</Button>
							</div>
							<p v-if="order.deal" class="-mt-3 text-sm text-ink-gray-6">
								As on the deal: each quantity can differ by
								{{ order.deal.tolerance }}%, and the rate can change.
							</p>
							<SellingLines
								:lines="lines"
								:limits="limits"
								:fixed="Boolean(order.deal)"
								@change="change"
								@remove="(index) => lines.splice(index, 1)"
							/>
						</FormCard>
						<SellingTotals
							v-if="lines.length"
							:lines="lines"
							:ready="countable"
							:count="count"
						/>
					</div>
					<div>
						<FormCard title="Order details">
							<div class="grid gap-4">
								<FormField
									v-slot="{ id }"
									label="Delivery date"
									hint="Every item takes this date when you change it."
								>
									<!-- a date already past stays until it is changed -->
									<DateField
										:id="id"
										v-model="date"
										:min="today"
										label="Delivery date"
									/>
								</FormField>
								<FormField
									v-for="field in order.fields"
									:key="field.fieldname"
									v-slot="{ id }"
									:label="field.label"
									:hint="field.hint"
								>
									<SelectField
										v-if="field.options"
										:id="id"
										v-model="answers[field.fieldname]"
										:options="field.options"
										:label="field.label"
										:allow-empty="!field.required"
										placeholder="Pick one"
									/>
									<DateField
										v-else-if="field.type === 'Date'"
										:id="id"
										v-model="answers[field.fieldname]"
										:label="field.label"
										:clearable="!field.required"
									/>
									<input
										v-else
										:id="id"
										v-model="answers[field.fieldname]"
										type="text"
										class="field"
									/>
								</FormField>
							</div>
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>
		<FormFooter
			v-if="order"
			label="Save changes"
			wide
			:note="note"
			:error="error"
			:loading="saving"
			:disabled="!hasChanges || Boolean(problem)"
			@submit="save"
		/>
		<ProductPicker
			v-if="order && !order.deal"
			v-model="picking"
			v-model:lines="lines"
			title="Add items"
			:customer="order.customer"
			:subtitle="`For ${order.customer_name}`"
			on="order"
			deal
		/>
	</div>
</template>

<script setup>
// A draft sales order, changed by someone ERPNext lets edit it (sales_one/order_edit.py). Only what changed
// is sent. An order made from a deal keeps the deal's items.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import PageBody from "@/components/PageBody.vue";
import ProductPicker from "@/components/ProductPicker.vue";
import SelectField from "@/components/SelectField.vue";
import SellingLines from "@/components/SellingLines.vue";
import SellingTotals from "@/components/SellingTotals.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { goBack } from "@/utils/back";
import { dealLimits } from "@/utils/dealMatch";
import { toast } from "@/utils/toast";

const props = defineProps({ name: { type: String, required: true } });
const router = useRouter();
const orderPage = { name: "Order", params: { name: props.name } };
const today = dayjs().format("YYYY-MM-DD");

const order = ref(null);
const loading = ref(false);
const loadError = ref("");
const lines = ref([]);
const date = ref("");
const answers = reactive({});
const picking = ref(false);
const saving = ref(false);
const error = ref("");

const sent = (rows) =>
	rows.map(({ row, item_code, qty, rate }) => ({ row, item_code, qty, rate }));
function change(index, values) {
	lines.value = lines.value.map((line, at) => (at === index ? { ...line, ...values } : line));
}
const limits = computed(() =>
	order.value?.deal ? dealLimits(order.value.deal, lines.value) : []
);

const changes = computed(() => {
	if (!order.value) return {};
	const changed = {};
	const items = sent(lines.value);
	if (JSON.stringify(items) !== JSON.stringify(sent(order.value.lines))) changed.items = items;
	if (date.value !== order.value.delivery_date) changed.delivery_date = date.value;
	const fields = order.value.fields.filter(
		(field) => (answers[field.fieldname] || "") !== field.value
	);
	if (fields.length)
		changed.fields = Object.fromEntries(
			fields.map((field) => [field.fieldname, answers[field.fieldname] || ""])
		);
	return changed;
});
const hasChanges = computed(() => Object.keys(changes.value).length > 0);
const problem = computed(() => {
	const { items } = changes.value;
	if (items) {
		if (!items.length) return "An order needs at least one item.";
		if (items.some((line) => !(line.qty > 0))) return "Type the quantity of every item.";
		if (items.some((line) => line.rate == null)) return "Type the rate of every item.";
		if (limits.value.some((limit) => limit?.off))
			return `A quantity is more than ${order.value.deal.tolerance}% away from the deal.`;
	}
	const empty = order.value.fields.find(
		(field) => field.required && !answers[field.fieldname]?.trim()
	);
	return empty ? `Fill in ${empty.label}.` : "";
});
const note = computed(() => (hasChanges.value ? problem.value : "Nothing changed yet."));

const countable = computed(() =>
	lines.value.every((line) => line.qty > 0 && line.rate != null)
		? JSON.stringify(sent(lines.value))
		: ""
);
const count = () =>
	post("sales_one.api.create.get_order_edit_totals", {
		name: props.name,
		values: { items: sent(lines.value) },
	});

async function load() {
	loading.value = true;
	loadError.value = "";
	try {
		const start = await get("sales_one.api.create.get_order_edit", { name: props.name });
		lines.value = start.lines.map((line) => ({ ...line }));
		date.value = start.delivery_date;
		for (const field of start.fields) answers[field.fieldname] = field.value;
		order.value = start;
	} catch (e) {
		loadError.value = errorText(e, "The order couldn't be opened. Try again.");
	} finally {
		loading.value = false;
	}
}

async function save() {
	saving.value = true;
	error.value = "";
	try {
		await post("sales_one.api.create.update_sales_order", {
			name: props.name,
			values: { ...changes.value, modified: order.value.modified },
		});
		toast.success(`${props.name} saved`);
		goBack(router, orderPage);
	} catch (e) {
		error.value = errorText(e, "The changes couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

load();
</script>
