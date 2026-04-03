document.addEventListener('DOMContentLoaded', () => {
    // ==========================================
    // HERO SECTION ANIMATIONS (Physics & Parallax)
    // ==========================================
    const heroSection = document.querySelector('.hero-section');
    const robotWrapper = document.getElementById('robot-wrapper');
    const logoLayer = document.getElementById('logo-layer');
    const robotInner = document.querySelector('.robot-inner');

    // Performance: Disable interaction during entrance animation
    let isInteractive = false;

    // Delayed Initialization
    if (robotInner) {
        setTimeout(() => {
            robotInner.classList.add('ready'); // Start shadow transition
            isInteractive = true; // Enable mouse interaction
        }, 1500); // 1.5s delay (Entrance is ~1s)
    }

    if (heroSection && robotWrapper && logoLayer) {
        // Target position (where the mouse is)
        let targetX = 0;
        let targetY = 0;

        // Current position (where the animation is right now)
        let currentX = 0;
        let currentY = 0;

        // Linear Interpolation helper
        const lerp = (start, end, factor) => start + (end - start) * factor;

        const updateAnimation = () => {
            // Smoothly move current values towards target values
            // 0.08 factor triggers the "heavy/smooth" feel. Lower = smoother/slower.
            currentX = lerp(currentX, targetX, 0.08);
            currentY = lerp(currentY, targetY, 0.08);

            // 3D Tilt for Robot
            const tiltX = currentY * -12;
            const tiltY = currentX * 12;

            robotWrapper.style.transform = `perspective(800px) rotateX(${tiltX}deg) rotateY(${tiltY}deg) scale(1.05)`;

            // Parallax for Logo
            const logoX = currentX * -35;
            const logoY = currentY * -25;
            logoLayer.style.transform = `translate3d(${logoX}px, ${logoY}px, 0)`;

            // Keep loop running to handle the interpolation decay
            requestAnimationFrame(updateAnimation);
        };

        // Start the loop
        updateAnimation();

        heroSection.addEventListener('mousemove', (e) => {
            if (!isInteractive) return;

            const { innerWidth, innerHeight } = window;
            // Update TARGET values on mouse move (Normalized -1 to 1)
            targetX = (e.clientX / innerWidth - 0.5) * 2;
            targetY = (e.clientY / innerHeight - 0.5) * 2;
        });

        // Reset on mouse leave
        heroSection.addEventListener('mouseleave', () => {
            targetX = 0;
            targetY = 0;
        });
    }

    // ==========================================
    // FEATURE CAROUSEL
    // ==========================================
    const track = document.getElementById('track');
    if (track) {
        const slides = Array.from(track.children);
        const indicatorsContainer = document.getElementById('indicators');
        let currentIndex = 0;
        let isHovered = false;
        let interval;

        // Create dots
        if (indicatorsContainer) {
            slides.forEach((_, index) => {
                const dot = document.createElement('div');
                dot.classList.add('indicator');
                if (index === 0) dot.classList.add('active');
                dot.addEventListener('click', () => {
                    currentIndex = index;
                    updateCarousel();
                });
                indicatorsContainer.appendChild(dot);
            });
        }

        const dots = indicatorsContainer ? Array.from(indicatorsContainer.children) : [];

        function updateCarousel() {
            track.style.transform = `translateX(-${currentIndex * 100}%)`;
            dots.forEach(d => d.classList.remove('active'));
            if (dots[currentIndex]) {
                dots[currentIndex].classList.add('active');
            }
        }

        function nextSlide() {
            currentIndex = (currentIndex + 1) % slides.length;
            updateCarousel();
        }

        // Auto Play
        function startAutoPlay() {
            interval = setInterval(() => {
                if (!isHovered) nextSlide();
            }, 4000); // 4 seconds
        }

        startAutoPlay();

        // Pause on Hover
        const container = document.querySelector('.carousel-container');
        if (container) {
            container.addEventListener('mouseenter', () => isHovered = true);
            container.addEventListener('mouseleave', () => isHovered = false);
        }

        // Resize handling
        window.addEventListener('resize', updateCarousel);
    }
    // ==========================================
    // CUSTOM SMOOTH SCROLL (2000ms Duration)
    // ==========================================

    // Easing function for smooth animation
    function easeInOutQuad(t, b, c, d) {
        t /= d / 2;
        if (t < 1) return c / 2 * t * t + b;
        t--;
        return -c / 2 * (t * (t - 2) - 1) + b;
    }

    function smoothScrollTo(target, duration) {
        const targetElement = document.querySelector(target);
        if (!targetElement) return;

        const startPosition = window.pageYOffset;
        // Account for fixed header offset (approx 80px) if needed, 
        // but css scroll-margin-top handles it better usually. 
        // We calculate targetPosition relative to document.
        const headerOffset = 80;
        const targetPosition = targetElement.getBoundingClientRect().top + window.pageYOffset - headerOffset;
        const distance = targetPosition - startPosition;
        let startTime = null;

        function animation(currentTime) {
            if (startTime === null) startTime = currentTime;
            const timeElapsed = currentTime - startTime;
            const run = easeInOutQuad(timeElapsed, startPosition, distance, duration);

            window.scrollTo(0, run);

            if (timeElapsed < duration) {
                requestAnimationFrame(animation);
            }
        }

        requestAnimationFrame(animation);
    }

    // Intercept navbar links
    document.querySelectorAll('nav a[href*="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const href = this.getAttribute('href');
            // Extract hash part
            const hashIndex = href.indexOf('#');
            if (hashIndex !== -1) {
                const hash = href.substring(hashIndex);
                // Check if target exists on this page
                if (document.querySelector(hash)) {
                    e.preventDefault();
                    smoothScrollTo(hash, 2000); // 2000ms duration
                }
            }
        });
    });
});
