/**
 * Browser/Node port of spex_pod_planner (Python). Same catalog, packer, privacy
 * heuristic and SVG/CSV export so the static demo matches the CLI.
 *
 * Usage (browser): <script src="planner.js"></script> then SpexPodPlanner.compute(...)
 * Usage (node):    const {compute, loadCatalog} = require("./planner.js");
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.SpexPodPlanner = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const PRIVACY_BANDS = [
    [15.0, "low", "Conversation is still easy to follow outside the pod."],
    [25.0, "moderate", "Speech is muffled; short phrases may still be intelligible nearby."],
    [30.0, "high", "Most speech content is hard to follow at a short distance."],
    [35.0, "very_high", "Suitable for confidential calls in a typical open office, subject to site noise."],
  ];

  const FILL = {
    "one-max": "#cfe3ff",
    "one-plus": "#b9d4fb",
    "two-max": "#cdeede",
    "four-max": "#ffe6bd",
    "six-max": "#f3cfe3",
  };

  function pyRound(x, ndigits) {
    // Python 3 bankers' rounding to `ndigits` decimal places.
    const p = Math.pow(10, ndigits);
    const y = x * p;
    const sign = y < 0 ? -1 : 1;
    const ay = Math.abs(y);
    const frac = ay - Math.floor(ay);
    let n;
    if (Math.abs(frac - 0.5) < 1e-10) {
      const floor = Math.floor(ay);
      n = sign * (floor % 2 === 0 ? floor : floor + 1);
    } else {
      n = sign * Math.round(ay);
    }
    return n / p;
  }

  function parseModel(raw) {
    const ext = raw.external_mm;
    const inn = raw.internal_mm;
    const model = {
      id: raw.id,
      name: raw.name,
      seats: raw.seats | 0,
      use_cases: raw.use_cases || [],
      external_mm: [ext.w | 0, ext.d | 0, ext.h | 0],
      internal_mm: [inn.w | 0, inn.d | 0, inn.h | 0],
      net_weight_kg: +raw.net_weight_kg,
      airflow_m3_per_min: +raw.airflow_m3_per_min,
      published_sound_reduction_db: +raw.published_sound_reduction_db,
      url: raw.url,
    };
    model.footprint_m2 = (model.external_mm[0] / 1000) * (model.external_mm[1] / 1000);
    return model;
  }

  function loadCatalog(payload) {
    const models = payload.models.map(parseModel);
    return {
      models: models,
      source: payload.source || "",
      get: function (id) {
        const found = models.find(
          (m) => m.id === id || m.name.toLowerCase() === String(id).toLowerCase()
        );
        if (!found) {
          throw new Error(
            "Unknown model " + JSON.stringify(id) + ". Known ids: " + models.map((m) => m.id).join(", ")
          );
        }
        return found;
      },
      recommend: function (people) {
        return models
          .filter((m) => m.seats >= people)
          .slice()
          .sort((a, b) => a.footprint_m2 - b.footprint_m2 || a.seats - b.seats);
      },
    };
  }

  function classifyReduction(reductionDb) {
    let band = "low";
    let guidance = PRIVACY_BANDS[0][2];
    for (const [threshold, name, text] of PRIVACY_BANDS) {
      if (reductionDb >= threshold) {
        band = name;
        guidance = text;
      }
    }
    return [band, guidance];
  }

  function screenPrivacy(model, ambientDb, insideSpeechDb) {
    if (ambientDb < 20 || ambientDb > 80) {
      throw new Error("ambient_db should be a realistic open-office value, roughly 20–80 dB.");
    }
    if (insideSpeechDb < 40 || insideSpeechDb > 85) {
      throw new Error("inside_speech_db should be a realistic talker level, roughly 40–85 dB.");
    }
    const reduction = model.published_sound_reduction_db;
    const outside = insideSpeechDb - reduction;
    let [band, guidance] = classifyReduction(reduction);
    const margin = ambientDb - outside;
    if (margin >= 10 && (band === "moderate" || band === "high")) {
      guidance = guidance + " Residual speech is likely masked by ambient noise.";
    } else if (margin < 0) {
      guidance = guidance + " Ambient is quieter than residual speech; privacy may feel weaker.";
    }
    return {
      model_id: model.id,
      model_name: model.name,
      published_reduction_db: reduction,
      ambient_db: ambientDb,
      estimated_outside_speech_db: pyRound(outside, 1),
      band: band,
      guidance: guidance,
    };
  }

  function planLayout(catalog, roomW, roomD, modelIds, aisleMm, doorClearanceMm) {
    if (roomW <= 0 || roomD <= 0) throw new Error("Room dimensions must be positive.");
    if (aisleMm < 0 || doorClearanceMm < 0) throw new Error("Clearances cannot be negative.");

    const placements = [];
    const notes = [];
    let cursorX = 0;
    let rowY = 0;
    let rowH = 0;

    for (const modelId of modelIds) {
      const model = catalog.get(modelId);
      const w = model.external_mm[0];
      const d = model.external_mm[1];
      const orientations = [
        [w, d, w, d + doorClearanceMm, false],
        [d, w, d, w + doorClearanceMm, true],
      ];
      let spot = null;
      const rowIsEmpty = placements.length === 0 || cursorX === 0;
      const attempts = [[cursorX, rowY]];
      if (!rowIsEmpty) attempts.push([0, rowY + rowH + aisleMm]);
      for (const [x, y] of attempts) {
        for (const [bw, bd, cw, cd, rotated] of orientations) {
          if (x + cw <= roomW && y + cd <= roomD) {
            spot = [x, y, bw, bd, cw, cd, rotated];
            break;
          }
        }
        if (spot) break;
      }
      if (!spot) {
        notes.push(
          "Could not place " + model.name + " (" + model.id + ") in " + roomW + "x" + roomD +
            " mm with aisle=" + aisleMm + " mm and door_clearance=" + doorClearanceMm + " mm."
        );
        continue;
      }
      const [x, y, bw, bd, cw, cd, rotated] = spot;
      if (y !== rowY) {
        rowY = y;
        rowH = 0;
      }
      rowH = Math.max(rowH, cd);
      placements.push({
        model_id: model.id,
        model_name: model.name,
        x_mm: x,
        y_mm: y,
        width_mm: cw,
        depth_mm: cd,
        rotated: rotated,
        body_width_mm: bw,
        body_depth_mm: bd,
      });
      cursorX = x + cw + aisleMm;
    }

    const used = placements.reduce((s, p) => s + (p.width_mm / 1000) * (p.depth_mm / 1000), 0);
    const room = (roomW / 1000) * (roomD / 1000);
    if (notes.length === 0) {
      notes.push("All requested pods fit with the configured aisle and door clearance.");
    }
    notes.push(
      "Door clearance is reserved on the depth axis of each placement; verify actual door swing on drawings."
    );
    const usedM2 = pyRound(used, 3);
    const roomM2 = pyRound(room, 3);
    return {
      room_w_mm: roomW,
      room_d_mm: roomD,
      aisle_mm: aisleMm,
      door_clearance_mm: doorClearanceMm,
      placements: placements,
      used_floor_m2: usedM2,
      room_floor_m2: roomM2,
      notes: notes,
      requested: modelIds.length,
      utilization: roomM2 <= 0 ? 0 : usedM2 / roomM2,
      get all_placed() {
        return this.placements.length === this.requested;
      },
    };
  }

  function meetingPodsFor(catalog, teamSize) {
    if (teamSize < 1) throw new Error("team_size must be at least 1.");
    if (catalog.models.length === 0) throw new Error("Catalog is empty.");
    const biggest = catalog.models.reduce((a, b) =>
      a.seats > b.seats || (a.seats === b.seats && a.footprint_m2 < b.footprint_m2) ? a : b
    );
    const pods = [];
    let remaining = teamSize;
    while (remaining > biggest.seats) {
      pods.push(biggest);
      remaining -= biggest.seats;
    }
    pods.push(catalog.recommend(remaining)[0]);
    return pods;
  }

  function planRoom(catalog, opts) {
    const roomW = opts.room_w_mm;
    const roomD = opts.room_d_mm;
    const teamSize = opts.team_size;
    const callPods = opts.call_pods || 0;
    const aisleMm = opts.aisle_mm == null ? 900 : opts.aisle_mm;
    const doorMm = opts.door_clearance_mm == null ? 600 : opts.door_clearance_mm;
    const ambientDb = opts.ambient_db == null ? 45 : opts.ambient_db;
    const speechDb = opts.inside_speech_db == null ? 60 : opts.inside_speech_db;
    if (callPods < 0) throw new Error("call_pods cannot be negative.");

    const meeting = meetingPodsFor(catalog, teamSize);
    const singles = catalog.models.filter((m) => m.seats === 1);
    const callModel = singles.length
      ? singles.reduce((a, b) => (a.footprint_m2 < b.footprint_m2 ? a : b))
      : null;
    if (callPods && !callModel) throw new Error("Catalog has no single-seat model for call pods.");

    function build(nCall) {
      const ids = meeting.map((m) => m.id).concat(callModel && nCall ? Array(nCall).fill(callModel.id) : []);
      return [ids, planLayout(catalog, roomW, roomD, ids, aisleMm, doorMm)];
    }

    const notes = [];
    const totalRequested = meeting.length + (callModel ? callPods : 0);
    let [ids, plan] = build(callPods);
    if (!plan.all_placed && callPods > 0) {
      for (let n = callPods - 1; n >= 0; n--) {
        const [ids2, plan2] = build(n);
        if (plan2.all_placed) {
          notes.push(
            "Only " + n + " of " + callPods +
              " requested call pods fit together with the meeting pod(s) in this room; showing the largest set that fits."
          );
          ids = ids2;
          plan = plan2;
          break;
        }
      }
    }
    if (!plan.all_placed) {
      notes.push(
        "The recommended meeting pod(s) do not fit in this room with the chosen clearances. " +
          "Try a larger room, smaller aisle/door clearance, or a smaller group."
      );
    }
    const seen = {};
    const privacy = [];
    for (const p of plan.placements) {
      if (!seen[p.model_id]) {
        seen[p.model_id] = true;
        privacy.push(screenPrivacy(catalog.get(p.model_id), ambientDb, speechDb));
      }
    }
    return {
      team_size: teamSize,
      call_pods_requested: callPods,
      requested_ids: ids,
      layout: plan,
      privacy: privacy,
      notes: notes,
      total_requested: totalRequested,
      get fits() {
        return plan.all_placed && plan.placements.length === totalRequested;
      },
    };
  }

  function escapeXml(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function fillFor(modelId) {
    const key = modelId.replace(/^spex-/, "");
    return FILL[key] || "#e0e0e0";
  }

  function layoutToCsv(plan) {
    const header = "index,model_id,model_name,x_mm,y_mm,body_width_mm,body_depth_mm,cell_width_mm,cell_depth_mm,rotated";
    const rows = plan.placements.map(function (p, i) {
      return [
        i + 1,
        p.model_id,
        p.model_name,
        p.x_mm,
        p.y_mm,
        p.body_width_mm,
        p.body_depth_mm,
        p.width_mm,
        p.depth_mm,
        p.rotated ? "true" : "false",
      ].join(",");
    });
    return header + "\n" + rows.join("\n") + (rows.length ? "\n" : "");
  }

  function layoutToSvg(plan, opts) {
    opts = opts || {};
    const maxWidthPx = opts.max_width_px == null ? 900 : opts.max_width_px;
    const responsive = !!opts.responsive;
    const scale = maxWidthPx / plan.room_w_mm;
    const pad = 24;
    const titleH = 30;
    const width = Math.round(plan.room_w_mm * scale);
    const height = Math.round(plan.room_d_mm * scale);
    const totalW = width + 2 * pad;
    const totalH = height + 2 * pad + titleH;
    const fmt1 = (v) => pyRound(v, 1).toFixed(1);
    const px = (v) => fmt1(v * scale);
    const sizeAttr = responsive
      ? 'style="width:100%;height:auto" '
      : 'width="' + totalW + '" height="' + totalH + '" ';
    const out = [
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + totalW + " " + totalH + '" ' +
        sizeAttr + 'font-family="ui-sans-serif, system-ui, sans-serif">',
      "<defs>",
      '<pattern id="clr" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
        '<line x1="0" y1="0" x2="0" y2="8" stroke="#b8b8b8" stroke-width="2"/></pattern>',
      "</defs>",
      '<rect width="' + totalW + '" height="' + totalH + '" fill="#ffffff"/>',
      '<text x="' + pad + '" y="20" font-size="14" fill="#222">Room ' +
        (plan.room_w_mm / 1000).toFixed(2) + " x " + (plan.room_d_mm / 1000).toFixed(2) +
        " m - " + plan.placements.length + "/" + plan.requested + " pods placed - " +
        (plan.utilization * 100).toFixed(0) + "% of floor reserved</text>",
      '<g transform="translate(' + pad + "," + (pad + titleH) + ')">',
      '<rect x="0" y="0" width="' + width + '" height="' + height + '" fill="#fafafa" stroke="#333" stroke-width="2"/>',
    ];
    for (const p of plan.placements) {
      const bw = p.body_width_mm || p.width_mm;
      const bd = p.body_depth_mm || p.depth_mm;
      const labelLines = [p.model_name, bw + "x" + bd + " mm"];
      const fill = fillFor(p.model_id);
      if (p.depth_mm > bd) {
        out.push(
          '<rect x="' + px(p.x_mm) + '" y="' + px(p.y_mm + bd) + '" width="' + px(p.width_mm) +
            '" height="' + px(p.depth_mm - bd) + '" fill="url(#clr)" stroke="#b8b8b8" stroke-dasharray="4 3"/>'
        );
      }
      out.push(
        '<rect x="' + px(p.x_mm) + '" y="' + px(p.y_mm) + '" width="' + px(bw) + '" height="' +
          px(bd) + '" fill="' + fill + '" stroke="#1d4ed8" stroke-width="1.5"/>'
      );
      const cx = p.x_mm + bw / 2;
      const cy = p.y_mm + bd / 2;
      const size = bw * scale > 90 ? 12 : 9;
      labelLines.forEach(function (line, i) {
        out.push(
          '<text x="' + px(cx) + '" y="' + fmt1(parseFloat(px(cy)) + (i - 0.3) * (size + 3)) +
            '" text-anchor="middle" font-size="' + size + '" fill="#111">' + escapeXml(line) + "</text>"
        );
      });
    }
    out.push("</g>");
    out.push(
      '<text x="' + pad + '" y="' + (totalH - 6) + '" font-size="10" fill="#666">' +
        "Solid = pod body, hatched = door clearance. Planning aid only - verify on site drawings.</text>"
    );
    out.push("</svg>");
    return out.join("\n") + "\n";
  }

  function compute(catalog, teamSize, callPods, roomWM, roomDM, aisleMm, doorMm, ambientDb, speechDb) {
    try {
      const result = planRoom(catalog, {
        room_w_mm: Math.round(Number(roomWM) * 1000),
        room_d_mm: Math.round(Number(roomDM) * 1000),
        team_size: teamSize | 0,
        call_pods: callPods | 0,
        aisle_mm: aisleMm | 0,
        door_clearance_mm: doorMm | 0,
        ambient_db: Number(ambientDb),
        inside_speech_db: Number(speechDb),
      });
      const lay = result.layout;
      const meeting = [];
      const seenName = {};
      for (const id of result.requested_ids) {
        if (id === "spex-one-max") continue;
        const name = catalog.get(id).name;
        if (!seenName[name]) {
          seenName[name] = true;
          meeting.push(name);
        }
      }
      meeting.sort();
      return {
        error: null,
        fits: result.fits,
        placed: lay.placements.length,
        requested: result.total_requested,
        room_w_m: Number(roomWM),
        room_d_m: Number(roomDM),
        used_m2: lay.used_floor_m2,
        room_m2: lay.room_floor_m2,
        utilization: lay.utilization,
        team_size: teamSize | 0,
        meeting_pods: meeting,
        notes: result.notes.concat(lay.notes),
        rows: lay.placements.map(function (p, i) {
          return [i + 1, p.model_name, p.x_mm, p.y_mm, p.body_width_mm, p.body_depth_mm, p.rotated ? "yes" : "no"];
        }),
        privacy: result.privacy.map(function (s) {
          return {
            model: s.model_name,
            outside_db: s.estimated_outside_speech_db,
            ambient_db: s.ambient_db,
            band: s.band,
            guidance: s.guidance,
          };
        }),
        svg: layoutToSvg(lay, { responsive: true }),
        csv: layoutToCsv(lay),
      };
    } catch (exc) {
      return { error: String(exc.message || exc) };
    }
  }

  return {
    loadCatalog: loadCatalog,
    planLayout: planLayout,
    planRoom: planRoom,
    meetingPodsFor: meetingPodsFor,
    screenPrivacy: screenPrivacy,
    classifyReduction: classifyReduction,
    layoutToSvg: layoutToSvg,
    layoutToCsv: layoutToCsv,
    compute: compute,
    pyRound: pyRound,
  };
});
