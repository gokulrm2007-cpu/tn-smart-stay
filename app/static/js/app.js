/* TN Smart Stay – Client-side Interactivity */

document.addEventListener("DOMContentLoaded", () => {
  // 1. Dynamic Area dropdown when District changes (search forms, hero, predictors)
  document.querySelectorAll("[data-district-target]").forEach((districtSelect) => {
    districtSelect.addEventListener("change", async () => {
      const targetId = districtSelect.getAttribute("data-district-target");
      const targetEl = document.getElementById(targetId);
      if (!targetEl) return;

      const districtId = districtSelect.value;
      const isDatalist = targetEl.tagName === "DATALIST";
      if (isDatalist) {
        targetEl.innerHTML = "";
      } else {
        targetEl.innerHTML = '<option value="">All Areas</option>';
      }

      if (!districtId) return;
      try {
        const res = await fetch(`/api/districts/${districtId}/areas`);
        if (!res.ok) return;
        const areas = await res.json();
        areas.forEach((a) => {
          const opt = document.createElement("option");
          if (isDatalist) {
            opt.value = a.name;
          } else {
            opt.value = a.id;
            opt.textContent = a.pincode ? `${a.name} (${a.pincode})` : a.name;
          }
          targetEl.appendChild(opt);
        });
      } catch (err) {
        console.warn("Could not load areas:", err);
      }
    });
  });

  // 2. PG Details Gallery Switcher
  const mainImg = document.getElementById("gallery-main-img");
  const mainCaption = document.getElementById("gallery-main-caption");
  if (mainImg) {
    document.querySelectorAll(".gallery-thumb").forEach((btn) => {
      btn.addEventListener("click", () => {
        const src = btn.getAttribute("data-src");
        const caption = btn.getAttribute("data-caption") || "";
        if (src) {
          mainImg.src = src;
          mainImg.alt = caption || "PG photo";
        }
        if (mainCaption) mainCaption.textContent = caption;
        document.querySelectorAll(".gallery-thumb").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
      });
    });
  }

  // 3. Auto-fallback for any image that fails to load
  document.querySelectorAll("img").forEach((img) => {
    img.addEventListener("error", () => {
      if (!img.dataset.fallbackApplied) {
        img.dataset.fallbackApplied = "1";
        img.src = "/static/images/pg-fallback.svg";
      }
    });
  });

  // 4. Sync sharing count <-> room type on PG Rent Prediction page
  const roomTypeSel = document.getElementById("pg_rent_room_type");
  const sharingSel = document.getElementById("pg_rent_sharing_count");
  if (roomTypeSel && sharingSel) {
    const map = { Single: "1", Double: "2", Triple: "3", "Four Sharing": "4" };
    roomTypeSel.addEventListener("change", () => {
      if (map[roomTypeSel.value]) sharingSel.value = map[roomTypeSel.value];
    });
  }

  // 5. Accessible password visibility toggles
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;
      const isHidden = input.type === "password";
      input.type = isHidden ? "text" : "password";
      btn.setAttribute("aria-pressed", String(isHidden));
      const icon = btn.querySelector("i");
      if (icon) {
        icon.className = isHidden ? "bi bi-eye-slash" : "bi bi-eye";
      }
    });
  });

  // 6. Initialize live AJAX filtering on PG Catalog page (progressive enhancement)
  const ajaxFilterForm = document.getElementById("pg-filter-form");
  const pgGrid = document.getElementById("pg-results-grid");
  const resultCount = document.getElementById("pg-results-count");
  const paginationWrap = document.getElementById("pg-pagination-wrap");

  if (ajaxFilterForm && pgGrid && ajaxFilterForm.dataset.live === "true") {
    const fetchFiltered = async (params) => {
      const url = `/api/pgs?${params.toString()}`;
      pgGrid.style.opacity = "0.55";
      try {
        const res = await fetch(url);
        if (!res.ok) return;
        const data = await res.json();
        if (resultCount) {
          resultCount.textContent = `${data.total} PG listing${data.total === 1 ? "" : "s"} found`;
        }
        if (data.items.length === 0) {
          pgGrid.innerHTML = `
            <div class="col-12">
              <div class="glass-card p-5 text-center">
                <i class="bi bi-building-slash display-4 text-muted"></i>
                <h4 class="mt-3">No PGs found matching your filters</h4>
                <p class="text-muted mb-3">Try broadening your rent range, changing the room type, or clearing filters.</p>
                <a href="${window.location.pathname}" class="btn btn-tns-outline">Clear All Filters</a>
              </div>
            </div>`;
        } else {
          pgGrid.innerHTML = data.items.map(renderPgCard).join("");
        }
        if (paginationWrap) {
          paginationWrap.innerHTML = renderPagination(data, params);
          paginationWrap.querySelectorAll("[data-page]").forEach((lnk) => {
            lnk.addEventListener("click", (e) => {
              e.preventDefault();
              params.set("page", lnk.dataset.page);
              fetchFiltered(params);
              window.scrollTo({ top: pgGrid.offsetTop - 110, behavior: "smooth" });
            });
          });
        }
        // Keep browser URL in sync without reloading
        const cleanParams = new URLSearchParams(params);
        cleanParams.delete("forced_category");
        window.history.replaceState({}, "", `${window.location.pathname}?${cleanParams.toString()}`);
      } catch (err) {
        console.warn("AJAX filter fallback:", err);
      } finally {
        pgGrid.style.opacity = "1";
      }
    };

    ajaxFilterForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const params = new URLSearchParams(new FormData(ajaxFilterForm));
      params.set("page", "1");
      const forced = ajaxFilterForm.dataset.forcedCategory;
      if (forced) params.set("forced_category", forced);
      fetchFiltered(params);
    });
  }

  function escapeHtml(str) {
    return String(str || "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function formatInr(n) {
    return "₹" + Number(n || 0).toLocaleString("en-IN");
  }

  function renderPgCard(pg) {
    const catClass =
      pg.category === "Men's" ? "badge-cat-mens" : pg.category === "Women's" ? "badge-cat-womens" : "badge-cat-coliving";
    const statusBadge = pg.is_verified
      ? '<span class="badge rounded-pill badge-verified"><i class="bi bi-patch-check-fill me-1"></i>Verified</span>'
      : '<span class="badge rounded-pill badge-demo">Pending Review</span>';
    const sampleBadge = pg.is_sample
      ? '<span class="badge rounded-pill badge-demo ms-1">Sample</span>'
      : "";
    const availBadge =
      pg.available_beds > 0
        ? `<span class="text-success fw-semibold small"><i class="bi bi-door-open me-1"></i>${pg.available_beds} beds left</span>`
        : `<span class="text-danger fw-semibold small"><i class="bi bi-x-circle me-1"></i>Full</span>`;

    return `
      <div class="col-md-6 col-xl-4">
        <article class="pg-card h-100 d-flex flex-column">
          <div class="pg-card-media">
            <img src="${escapeHtml(pg.primary_image)}" alt="${escapeHtml(pg.name)}" loading="lazy" onerror="this.src='/static/images/pg-fallback.svg'">
            <div class="pg-badge-stack">
              <span class="badge rounded-pill ${catClass}">${escapeHtml(pg.category)}</span>
              <div>${statusBadge}${sampleBadge}</div>
            </div>
          </div>
          <div class="p-3 d-flex flex-column flex-grow-1">
            <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
              <h5 class="h6 mb-0 lh-sm">
                <a href="${escapeHtml(pg.url)}" class="card-link text-navy text-decoration-none">${escapeHtml(pg.name)}</a>
              </h5>
              ${pg.rating ? `<span class="badge bg-light text-dark border small"><i class="bi bi-star-fill text-warning me-1"></i>${pg.rating}</span>` : ""}
            </div>
            <p class="text-muted small mb-2"><i class="bi bi-geo-alt-fill text-teal me-1"></i>${escapeHtml(pg.area)}, ${escapeHtml(pg.district)}</p>
            <div class="d-flex flex-wrap gap-1 mb-3">
              ${pg.food_available ? '<span class="amenity-chip"><i class="bi bi-cup-hot"></i> Food</span>' : ""}
              ${pg.ac_available ? '<span class="amenity-chip"><i class="bi bi-snow"></i> AC</span>' : '<span class="amenity-chip">Non-AC</span>'}
              <span class="amenity-chip"><i class="bi bi-wifi"></i> Wi-Fi</span>
            </div>
            <div class="mt-auto pt-2 border-top d-flex justify-content-between align-items-center">
              <div>
                <div class="fw-bold text-navy fs-6">${formatInr(pg.min_rent)}<span class="text-muted fw-normal small">/mo</span></div>
                ${availBadge}
              </div>
              <a href="${escapeHtml(pg.url)}" class="btn btn-sm btn-tns-outline">View Details</a>
            </div>
          </div>
        </article>
      </div>`;
  }

  function renderPagination(data, params) {
    if (data.pages <= 1) return "";
    let html = '<nav aria-label="PG listings pagination"><ul class="pagination justify-content-center mb-0">';
    if (data.has_prev) {
      html += `<li class="page-item"><a class="page-link" href="#" data-page="${data.page - 1}">Previous</a></li>`;
    }
    const start = Math.max(1, data.page - 2);
    const end = Math.min(data.pages, data.page + 2);
    for (let p = start; p <= end; p++) {
      html += `<li class="page-item ${p === data.page ? "active" : ""}"><a class="page-link" href="#" data-page="${p}">${p}</a></li>`;
    }
    if (data.has_next) {
      html += `<li class="page-item"><a class="page-link" href="#" data-page="${data.page + 1}">Next</a></li>`;
    }
    html += "</ul></nav>";
    return html;
  }

  // 7. Quick confirmation for destructive buttons without inline onclick
  document.querySelectorAll("form[data-confirm]").forEach((f) => {
    f.addEventListener("submit", (e) => {
      if (!window.confirm(f.getAttribute("data-confirm"))) {
        e.preventDefault();
      }
    });
  });
});
