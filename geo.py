import streamlit as st
import streamlit.components.v1 as components

# Configuración de la página
st.set_page_config(page_title="Streamlit Dash", page_icon="🕹️")

st.title("🕹️ Streamlit Geometry Dash")
st.write("Presiona **Espacio** o **Clic** para saltar. ¡Evita los triángulos rojos!")

# Código del Juego (HTML + CSS + JS)
game_code = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { margin: 0; overflow: hidden; display: flex; justify-content: center; align-items: center; background-color: #0e1117; }
        canvas { border: 2px solid #ffffff; background-color: #000; display: block; }
    </style>
</head>
<body>
    <canvas id="gameCanvas"></canvas>

    <script>
        const canvas = document.getElementById("gameCanvas");
        const ctx = canvas.getContext("2d");

        canvas.width = 600;
        canvas.height = 300;

        // Variables del juego
        let player = { x: 50, y: 250, size: 30, dy: 0, jumpForce: 12, gravity: 0.6, grounded: false };
        let obstacles = [];
        let score = 0;
        let gameActive = true;
        let speed = 5;

        function spawnObstacle() {
            if (Math.random() < 0.02) {
                obstacles.push({ x: canvas.width, size: 30 });
            }
        }

        function update() {
            if (!gameActive) return;

            // Gravedad y Salto
            player.dy += player.gravity;
            player.y += player.dy;

            if (player.y + player.size > canvas.height - 10) {
                player.y = canvas.height - 10 - player.size;
                player.dy = 0;
                player.grounded = true;
            }

            // Obstáculos
            spawnObstacle();
            obstacles.forEach((obs, index) => {
                obs.x -= speed;
                
                // Colisión básica
                if (
                    player.x < obs.x + obs.size &&
                    player.x + player.size > obs.x &&
                    player.y + player.size > canvas.height - 10 - obs.size
                ) {
                    gameActive = false;
                    alert("Game Over! Score: " + score);
                    location.reload(); 
                }

                if (obs.x + obs.size < 0) {
                    obstacles.splice(index, 1);
                    score++;
                }
            });

            draw();
            requestAnimationFrame(update);
        }

        function draw() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);

            // Suelo
            ctx.strokeStyle = "white";
            ctx.beginPath(); ctx.moveTo(0, 290); ctx.lineTo(600, 290); ctx.stroke();

            // Jugador (Cubo)
            ctx.fillStyle = "#00ffcc";
            ctx.fillRect(player.x, player.y, player.size, player.size);

            // Obstáculos (Triángulos)
            ctx.fillStyle = "#ff4b4b";
            obstacles.forEach(obs => {
                ctx.beginPath();
                ctx.moveTo(obs.x, canvas.height - 10);
                ctx.lineTo(obs.x + obs.size / 2, canvas.height - 10 - obs.size);
                ctx.lineTo(obs.x + obs.size, canvas.height - 10);
                ctx.fill();
            });

            // Score
            ctx.fillStyle = "white";
            ctx.font = "20px Arial";
            ctx.fillText("Score: " + score, 20, 30);
        }

        // Controles
        window.addEventListener("keydown", (e) => {
            if (e.code === "Space" && player.grounded) {
                player.dy = -player.jumpForce;
                player.grounded = false;
            }
        });

        canvas.addEventListener("mousedown", () => {
            if (player.grounded) {
                player.dy = -player.jumpForce;
                player.grounded = false;
            }
        });

        update();
    </script>
</body>
</html>
"""

# Renderizar el juego
components.html(game_code, height=400)

st.info("💡 Nota: Streamlit corre principalmente en el servidor, pero este juego usa JS en el cliente para que sea fluido.")