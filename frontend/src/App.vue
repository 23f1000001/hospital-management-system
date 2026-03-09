<script>
import navbar from "@/components/navbar.vue";
import footer from "@/components/footer.vue";
export default {
  data() {
    return {};
  },
  components: {
    navbar,
    footer,
  },
};
</script>

<template>
  <navbar />
  <router-view />
  <footer />
</template>

<style scoped></style>
