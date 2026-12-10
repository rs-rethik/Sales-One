<template>
	<template v-for="(part, index) in parts" :key="index"><wbr v-if="index" />{{ part }}</template>
</template>

<script setup>
// A code like "NAP_E1/GF/D01" or "JV/A101(INWARD)" that wraps after a "/" or "_" or before a "(",
// not in the middle of a part. <wbr> marks where it may wrap without adding a character, so a
// copied code is the code itself and pastes into search as is.
import { computed } from "vue";

const props = defineProps({ text: { type: String, default: "" } });

const parts = computed(() => (props.text || "").split(/(?<=[/_])|(?=\()/));
</script>
