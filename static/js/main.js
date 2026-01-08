document.getElementById("comment-form").addEventListener("submit", async function(e) {
  e.preventDefault();
  const postLink = document.getElementById("post_link").value;

  const response = await fetch("/fetch_comments", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ post_link: postLink })
  });

  const result = await response.json();

  if (result.error) {
    alert("Error: " + result.error);
    return;
  }

  document.getElementById("overall-emotion").innerText = result.overall_emotion;

  const ctx = document.getElementById("emotionChart").getContext("2d");
  new Chart(ctx, {
    type: "pie",
    data: {
      labels: ["Positive", "Negative", "Neutral"],
      datasets: [{
        data: [
          result.emotion_distribution.positive,
          result.emotion_distribution.negative,
          result.emotion_distribution.neutral
        ],
        backgroundColor: ["#28a745", "#dc3545", "#ffc107"]
      }]
    }
  });
});
