<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
const router = useRouter();

const email = ref("");
const password = ref("");
const loading = ref(false);
const errorMessage = ref("");

async function handleLogin() {
  loading.value = true;
  errorMessage.value = "";

  try {
    const res = await fetch("http://127.0.0.1:5000/auth/login", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        email: email.value,
        password: password.value,
      }),
    });

    const data = await res.json();

    if (!res.ok) {
      errorMessage.value = data.error || "Login failed";
      return;
    }

    localStorage.setItem(
      "user",
      JSON.stringify({
        id: data.id,
        username: data.username,
        email: data.email,
        role: data.role,
      }),
    );

    router.push("/");
  } catch (err) {
    errorMessage.value = "An error occurred during login";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <nav bar />
  <router-view />
  <div>
    <span>LOGIN</span>
    <form @submit.prevent="handleLogin">
      <input v-model="email" type="email" placeholder="Email" required />
      <input
        v-model="password"
        type="password"
        placeholder="Password"
        required
      />
      <button type="submit" :disabled="loading">
        {{ loading ? "Logging in..." : "Login" }}
      </button>
    </form>
  </div>

  <p v-if="errorMessage">{{ errorMessage }}</p>

  <footer />
</template>
