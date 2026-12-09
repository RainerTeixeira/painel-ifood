# -*- coding: utf-8 -*-
"""
ASGI wrapper for Streamlit app with custom routes.
This provides a /robots.txt endpoint to fix SEO issues.
"""
import streamlit as st
from starlette.responses import PlainTextResponse
from starlette.routing import Route


async def robots_txt(request):
    """Serve a proper robots.txt file for search engines."""
    return PlainTextResponse(
        content="""# robots.txt for Painel iFood Insights
User-agent: *
Allow: /

# Sitemap
Sitemap: https://painel-ifood-rainer.streamlit.app/sitemap.xml
""",
        media_type="text/plain",
    )


# Create the ASGI app with custom routes
app = st.App(
    "app.py",
    routes=[
        Route("/robots.txt", robots_txt, methods=["GET"]),
    ],
)


if __name__ == "__main__":
    app.run()