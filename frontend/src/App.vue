<script>
import NavBar from "@/components/navbar.vue";
import AppFooter from "@/components/footer.vue";
export default {
  data() {
    return {};
  },
  components: {
    NavBar,
    AppFooter,
  },
};
</script>

<template>
  <div class="hms-shell">
    <NavBar />
    <main class="hms-main container-fluid px-3 px-md-4">
      <router-view />
    </main>
    <AppFooter />
  </div>
</template>

<style scoped></style>
