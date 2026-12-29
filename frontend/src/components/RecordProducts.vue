<template>
	<ProductPicker
		v-model="browsing"
		v-model:lines="lines"
		title="Products"
		:subtitle="title"
		:customer="customer"
		:deal="doctype === 'CRM Deal'"
		:kept="Math.max(count - loaded, 0)"
		:save="save"
	/>
</template>

<script setup>
// The products of a lead or deal already made, changed in the product picker over the record's own page.
// open() reads the saved lines; the picker's Save keeps what changed.
import { ref } from "vue";
import ProductPicker from "@/components/ProductPicker.vue";
import { errorText, get, post } from "@/utils/api";
import { toast } from "@/utils/toast";

const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
	title: { type: String, default: "" },
	customer: { type: String, default: "" },
	// how many lines the record has: those the picker can't show stay (sales_one/products.py)
	count: { type: Number, default: 0 },
});
const emit = defineEmits(["saved"]);

const lines = ref([]);
const loaded = ref(0);
const browsing = ref(false);

async function open() {
	try {
		lines.value = await get("sales_one.api.create.get_record_products", {
			doctype: props.doctype,
			name: props.name,
		});
		loaded.value = lines.value.length;
		browsing.value = true;
	} catch (e) {
		toast.error(errorText(e, "The products couldn't be loaded. Try again."));
	}
}

async function save() {
	await post("sales_one.api.create.set_record_products", {
		doctype: props.doctype,
		name: props.name,
		items: lines.value.map((line) => ({
			item_code: line.item_code,
			qty: line.qty || 0,
			rate: line.rate,
		})),
	});
	toast.success("Products saved");
	emit("saved");
}

defineExpose({ open });
</script>
