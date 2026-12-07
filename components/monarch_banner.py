import streamlit.components.v1 as components


def render_monarch_flight_banner(
    height_px: int = 84,
    flap_speed_sec: float = 0.25,
    fly_speed_sec: float = 14.0,
) -> None:
    """Render Monarch-style butterflies flapping wings and flying left-to-right."""
    html_code = f"""
    <!doctype html>
    <html>
    <head>
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        html, body {{
          width: 100%;
          height: 100%;
          background: transparent;
          overflow: hidden;
        }}
        .monarch-flight-strip {{
          position: relative;
          width: 100%;
          height: {height_px}px;
          overflow: hidden;
          border-radius: 10px;
          background: linear-gradient(
            90deg,
            rgba(249, 115, 22, 0.14) 0%,
            rgba(56, 189, 248, 0.14) 50%,
            rgba(249, 115, 22, 0.14) 100%
          );
          border: 1px solid rgba(251, 146, 60, 0.35);
        }}
        .monarch-unit {{
          position: absolute;
          left: -90px;
          animation: flyLeftToRight {fly_speed_sec}s linear infinite;
        }}
        .monarch-unit.m1 {{
          top: 12px;
          animation-delay: 0s;
        }}
        .monarch-unit.m2 {{
          top: 34px;
          animation-duration: {fly_speed_sec * 1.2}s;
          animation-delay: -{fly_speed_sec * 0.35:.2f}s;
        }}
        .monarch-unit.m3 {{
          top: 20px;
          animation-duration: {fly_speed_sec * 0.9}s;
          animation-delay: -{fly_speed_sec * 0.7:.2f}s;
        }}
        .monarch-wings {{
          transform-origin: 60px 52px;
          animation: monarchFlap {flap_speed_sec}s ease-in-out infinite alternate;
        }}
        .monarch-unit.m2 .monarch-wings {{
          animation-duration: {flap_speed_sec * 1.15:.2f}s;
        }}
        .monarch-unit.m3 .monarch-wings {{
          animation-duration: {flap_speed_sec * 0.92:.2f}s;
        }}
        @keyframes flyLeftToRight {{
          0% {{
            transform: translateX(0px) translateY(0px) rotate(6deg);
          }}
          25% {{
            transform: translateX(28vw) translateY(-8px) rotate(-4deg);
          }}
          50% {{
            transform: translateX(56vw) translateY(7px) rotate(8deg);
          }}
          75% {{
            transform: translateX(84vw) translateY(-6px) rotate(-3deg);
          }}
          100% {{
            transform: translateX(calc(100vw + 140px)) translateY(0px) rotate(5deg);
          }}
        }}
        @keyframes monarchFlap {{
          0% {{
            transform: scaleY(1);
          }}
          100% {{
            transform: scaleY(0.22);
          }}
        }}
      </style>
    </head>
    <body>
      <div class="monarch-flight-strip" aria-hidden="true">
        <div class="monarch-unit m1">
          <svg width="56" height="46" viewBox="0 0 120 100">
            <g class="monarch-wings">
              <path d="M58,48 C34,10 4,14 10,45 C14,63 38,60 58,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M62,48 C86,10 116,14 110,45 C106,63 82,60 62,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M58,52 C33,58 18,80 34,90 C48,96 56,76 58,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <path d="M62,52 C87,58 102,80 86,90 C72,96 64,76 62,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <line x1="56" y1="45" x2="22" y2="27" stroke="#111827" stroke-width="2.5"/>
              <line x1="48" y1="50" x2="18" y2="45" stroke="#111827" stroke-width="2.2"/>
              <line x1="64" y1="45" x2="98" y2="27" stroke="#111827" stroke-width="2.5"/>
              <line x1="72" y1="50" x2="102" y2="45" stroke="#111827" stroke-width="2.2"/>
              <circle cx="15" cy="29" r="2.2" fill="#ffffff"/>
              <circle cx="105" cy="29" r="2.2" fill="#ffffff"/>
            </g>
            <ellipse cx="60" cy="54" rx="3.5" ry="20" fill="#111827"/>
          </svg>
        </div>

        <div class="monarch-unit m2">
          <svg width="46" height="38" viewBox="0 0 120 100">
            <g class="monarch-wings">
              <path d="M58,48 C34,10 4,14 10,45 C14,63 38,60 58,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M62,48 C86,10 116,14 110,45 C106,63 82,60 62,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M58,52 C33,58 18,80 34,90 C48,96 56,76 58,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <path d="M62,52 C87,58 102,80 86,90 C72,96 64,76 62,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
            </g>
            <ellipse cx="60" cy="54" rx="3.5" ry="20" fill="#111827"/>
          </svg>
        </div>

        <div class="monarch-unit m3">
          <svg width="50" height="41" viewBox="0 0 120 100">
            <g class="monarch-wings">
              <path d="M58,48 C34,10 4,14 10,45 C14,63 38,60 58,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M62,48 C86,10 116,14 110,45 C106,63 82,60 62,52 Z" fill="#f97316" stroke="#111827" stroke-width="4"/>
              <path d="M58,52 C33,58 18,80 34,90 C48,96 56,76 58,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
              <path d="M62,52 C87,58 102,80 86,90 C72,96 64,76 62,56 Z" fill="#fb923c" stroke="#111827" stroke-width="4"/>
            </g>
            <ellipse cx="60" cy="54" rx="3.5" ry="20" fill="#111827"/>
          </svg>
        </div>
      </div>
    </body>
    </html>
    """
    components.html(html_code, height=height_px + 8)
