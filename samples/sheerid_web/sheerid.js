
/**
 *   VERSION: 2.319.0
 *   BUILD_TIMESTAMP: 1794268496047
 *   BUILD_DATE: Mon Nov 09 2026 23:54:56 GMT+0000 (Coordinated Universal Time)
 *   BUILD_COMMIT: 463c6e4ba7ee1aa43f953f69c18351720a5c590a
 */
import { A as e, Dt as t, E as n, F as r, Lt as i, O as a, P as o, Q as s, T as c, b as l, bt as u, d, g as f, h as p, j as m, k as h, lt as g, m as _, mt as v, ot as y, p as b, pt as x, u as S, v as C, w, x as T, xt as E, y as D, yt as ee, zt as O } from "./chunk/empties-xLh6FzDA.js";
import { r as k, t as te } from "./chunk/jsx-runtime-h9ybVYa3.js";
import { D as A, E as j, M as ne, O as re, R as ie, S as ae, _ as oe, a as se, c as ce, d as le, f as ue, g as de, h as fe, i as pe, j as me, k as he, l as ge, m as _e, o as ve, s as ye, t as be } from "./chunk/programThemeGetters-BhNmQw7_.js";
import { S as M, b as N, h as xe, o as Se, x as Ce } from "./chunk/runtimeTypes-B2AGNJMT.js";
import { i as we, r as Te, t as P } from "./chunk/Message-DeYfEIfJ.js";
import { f as Ee, l as De, o as Oe, p as ke, s as Ae, t as je, u as Me } from "./chunk/VerificationApiClient-Cbdzk5JI.js";
import { n as Ne, t as Pe } from "./chunk/getInstallType-DlS_DNKt.js";
import { p as Fe } from "./chunk/ApiUrls-DfyeHZP4.js";
import { i as Ie, n as Le, r as Re } from "./chunk/TestingRouteOverrides-FmMiDhr9.js";
import { A as ze, D as Be, O as Ve, _ as He, a as Ue, b as We, c as Ge, d as Ke, f as qe, g as Je, h as Ye, i as Xe, j as Ze, k as Qe, l as $e, m as et, n as tt, o as nt, p as rt, r as it, s as at, t as ot, u as st, v as ct, y as lt } from "./chunk/FormFooterComponent-C_QzQOH4.js";
import { a as ut, i as dt, n as ft, r as pt, t as mt } from "./chunk/hooks-df3XJbin.js";
import { i as ht, s as gt, t as _t } from "./chunk/refs-Mq0rtW9K.js";
import { r as vt, t as F } from "./chunk/index.es-Dw43pp1V.js";
import { t as yt } from "./chunk/LogoComponent-Dwrer09q.js";
import { t as bt } from "./chunk/strings-DWLVdUcm.js";
import { t as xt } from "./chunk/AnnouncingHeader-C3W0VQzV.js";
//#region ../node_modules/react-i18next/dist/es/I18nextProvider.js
var I = /* @__PURE__ */ O(k());
function St({ i18n: e, defaultNS: t, children: n }) {
	let r = (0, I.useMemo)(() => ({
		i18n: e,
		defaultNS: t
	}), [e, t]);
	return (0, I.createElement)(we.Provider, { value: r }, n);
}
//#endregion
//#region ../node_modules/rtl-detect/lib/rtl-detect.js
var Ct = /* @__PURE__ */ i(((e, t) => {
	var n, r = n = {
		_regexEscape: /([\.\*\+\^\$\[\]\\\(\)\|\{\}\,\-\:\?])/g,
		_regexParseLocale: /^([a-zA-Z]*)([_\-a-zA-Z]*)$/,
		_escapeRegExpPattern: function(e) {
			return typeof e == "string" ? e.replace(n._regexEscape, "\\$1") : e;
		},
		_toLowerCase: function(e, t) {
			return typeof e == "string" ? e.toLowerCase() : t && e;
		},
		_toUpperCase: function(e, t) {
			return typeof e == "string" ? e.toUpperCase() : t && e;
		},
		_trim: function(e, t, r) {
			var i = [], a, o = function(e) {
				i.push("^" + e + "+|" + e + "+$");
			};
			if (typeof t == "boolean" && (r = t, t = null), typeof e != "string") return r && e;
			Array.isArray(t) && t.map(function(e) {
				o(n._escapeRegExpPattern(e));
			}), typeof t == "string" && o(n._escapeRegExpPattern(t)), t || o("\\s");
			var s = "(" + i.join("|") + ")";
			for (a = new RegExp(s, "g"); e.match(a);) e = e.replace(a, "");
			return e;
		},
		_parseLocale: function(e) {
			var t = n._regexParseLocale.exec(e), r, i, a;
			if (e && t) return t[2] = n._trim(t[2], ["-", "_"]), i = n._toLowerCase(t[1]), a = n._toUpperCase(t[2]) || a, r = {
				lang: i,
				countryCode: a
			}, r;
		},
		isRtlLang: function(e) {
			var t = n._parseLocale(e);
			if (t) return n._BIDI_RTL_LANGS.indexOf(t.lang) >= 0;
		},
		getLangDir: function(e) {
			return n.isRtlLang(e) ? "rtl" : "ltr";
		}
	};
	Object.defineProperty(n, "_BIDI_RTL_LANGS", {
		value: [
			"ae",
			"ar",
			"arc",
			"bcc",
			"bqi",
			"ckb",
			"dv",
			"fa",
			"glk",
			"he",
			"ku",
			"mzn",
			"nqo",
			"pnb",
			"prs",
			"ps",
			"sd",
			"ug",
			"ur",
			"yi"
		],
		writable: !1,
		enumerable: !0,
		configurable: !1
	}), t.exports = r;
})), wt = /* @__PURE__ */ i(((e, t) => {
	var n = Ct();
	t.exports = {
		isRtlLang: n.isRtlLang,
		getLangDir: n.getLangDir
	};
})), Tt = /* @__PURE__ */ O(ie(), 1), Et = /* @__PURE__ */ O(v(), 1), Dt = /* @__PURE__ */ O(Ee(), 1), Ot = /* @__PURE__ */ O(wt(), 1), L = {
	landingBackgroundColor: "#fff",
	landingPrimaryFontColor: "#000",
	landingBackgroundImage: "none",
	formBackgroundColor: "#fff",
	formPrimaryFontColor: "#000",
	formButtonColor: "#000",
	formButtonFontColor: "#fff",
	formLinkColor: "#005ddd",
	formH1FontColor: "#050608",
	formHelperFontColor: "#0009",
	formFont: "var(--sheerid-font-family-sans)",
	cssVariables: null,
	customStyles: null
}, kt = I.createContext(L), R = te(), z = {
	landingBackgroundColor: "--sheerid-landing-background-color",
	landingPrimaryFontColor: "--sheerid-landing-primary-font-color",
	landingBackgroundImage: "--sheerid-landing-background-image-url",
	formBackgroundColor: "--sheerid-color-bg",
	formPrimaryFontColor: "--sheerid-color-fg",
	formButtonColor: "--sheerid-form-button-color",
	formButtonFontColor: "--sheerid-form-button-font-color",
	formLinkColor: "--sheerid-form-link-color",
	formH1FontColor: "--sheerid-form-h1-font-color",
	formHelperFontColor: "--sheerid-form-helper-font-color",
	formFont: "--sheerid-font-family-body",
	cssVariables: null,
	customStyles: null
}, At = {
	"--sheerid-color-fg-05": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 5
	},
	"--sheerid-color-fg-10": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 10
	},
	"--sheerid-color-fg-20": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 20
	},
	"--sheerid-color-fg-30": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 30
	},
	"--sheerid-color-fg-40": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 40
	},
	"--sheerid-color-fg-50": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 50
	},
	"--sheerid-color-fg-60": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 60
	},
	"--sheerid-color-fg-70": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 70
	},
	"--sheerid-color-fg-80": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 80
	},
	"--sheerid-color-fg-90": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 90
	},
	"--sheerid-color-fg-t05": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 5
	},
	"--sheerid-color-fg-t10": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 10
	},
	"--sheerid-color-fg-t20": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 20
	},
	"--sheerid-color-fg-t30": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 30
	},
	"--sheerid-color-fg-t40": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 40
	},
	"--sheerid-color-fg-t50": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 50
	},
	"--sheerid-color-fg-t60": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 60
	},
	"--sheerid-color-fg-t70": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 70
	},
	"--sheerid-color-fg-t80": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 80
	},
	"--sheerid-color-fg-t90": {
		from: "transparent",
		to: "--sheerid-color-fg",
		percentage: 90
	},
	"--sheerid-color-warning": {
		from: "--sheerid-color-fg",
		to: "#cc8800",
		percentage: 60
	},
	"--sheerid-color-bg-alternate": {
		from: "--sheerid-color-bg",
		to: "--sheerid-color-fg",
		percentage: 3
	}
}, jt = ({ themeChoices: e, customCssFromOptions: t, children: n }) => {
	let r = (e) => window.self === window.top ? e.replace(/body,/g, "").replace(/label,/g, "").replace(/button\[type=('|")submit('|")\]\s*?\{[\s\S]*?\}\n?/g, "").replace(/a:link,\s+a:visited,\s+a:hover,\s+a:active\s*?\{[\s\S]*?\}\n?/g, "").replace(/h1\s*?\{[\s\S]*?\}\n?/g, "") : e, i = t || e?.customCss || "", a = i ? r(i) : null, o = e?.landingPage, s = o?.backgroundColor || L.landingBackgroundColor, c = o?.primaryFontColor || L.landingPrimaryFontColor, l = o?.backgroundImageUrl || L.landingBackgroundImage, u = e?.backgroundColor || L.formBackgroundColor, d = e?.primaryFontColor || L.formPrimaryFontColor, f = e?.buttonColor || L.formButtonColor, p = e?.buttonFontColor || L.formButtonFontColor, m = e?.linkColor || L.formLinkColor, h = e?.h1FontColor || L.formH1FontColor, g = e?.helperFontColor || L.formHelperFontColor, _ = e?.font || L.formFont, v = {
		[z.landingBackgroundColor]: s,
		[z.landingPrimaryFontColor]: c,
		[z.landingBackgroundImage]: l === L.landingBackgroundImage ? L.landingBackgroundImage : `url(${l})`,
		[z.formBackgroundColor]: u,
		[z.formPrimaryFontColor]: d,
		[z.formButtonColor]: f,
		[z.formButtonFontColor]: p,
		[z.formLinkColor]: m,
		[z.formH1FontColor]: h,
		[z.formHelperFontColor]: g,
		[z.formFont]: _ === L.formFont ? L.formFont : `${_}, var(--sheerid-font-family-sans)`,
		...Object.entries(At).reduce((e, [t, n]) => {
			let r = n.from.startsWith("--") ? `var(${n.from})` : n.from, i = n.to.startsWith("--") ? `var(${n.to})` : n.to;
			return e[t] = `color-mix(in oklab, ${r} ${100 - n.percentage}%, ${i} ${n.percentage}%)`, e;
		}, {})
	}, y = I.useRef(null), b = Ne() === Pe.cdnInlineIframe, x = Ne() === Pe.cdnModalIframe;
	return /* @__PURE__ */ (0, R.jsx)(kt.Provider, {
		value: {
			landingBackgroundColor: s,
			landingPrimaryFontColor: c,
			landingBackgroundImage: l,
			formBackgroundColor: u,
			formPrimaryFontColor: d,
			formButtonColor: f,
			formButtonFontColor: p,
			formLinkColor: m,
			formH1FontColor: h,
			formHelperFontColor: g,
			formFont: _,
			cssVariables: v,
			customStyles: a
		},
		children: /* @__PURE__ */ (0, R.jsxs)("div", {
			style: v,
			ref: y,
			"data-in-iframe": b,
			"data-in-modal": x,
			children: [a && /* @__PURE__ */ (0, R.jsx)("style", { children: a }), n]
		})
	});
}, Mt = (e, t, n) => ({
	minAge: t?.minAge || e?.minAge,
	maxAge: t?.maxAge || e?.maxAge,
	smsLoopEnabled: e?.smsLoopEnabled,
	strictMilitaryValidationEnabled: e?.strictMilitaryValidationEnabled,
	transitionalMilitaryValidityDays: e?.transitionalMilitaryValidityDays,
	currentStep: t?.currentStep,
	viewModel: n
}), Nt = {}, Pt = (e, t) => {
	M.log(`overrideComponent registering ${e}`), Nt[e] = t;
}, Ft = (e) => Nt[e] ? (M.log(`getOverridenComponent returning ${e}`), Nt[e]) : null, It = () => {
	Nt = {};
}, Lt = () => /* @__PURE__ */ (0, R.jsxs)("div", {
	className: "sid-spinner",
	"data-testid": "sid-spinner",
	children: [
		/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-spinner__frame" }),
		/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-spinner__frame" }),
		/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-spinner__frame" }),
		/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-spinner__frame" })
	]
});
//#endregion
//#region src/components/LoadingScreen/LoadingScreenMessage.tsx
function Rt({ step: e }) {
	return /* @__PURE__ */ (0, R.jsxs)("div", {
		className: "sid-loading-screen__message",
		children: [Ce(e) && /* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-loading-screen__message-header",
			role: "alert",
			children: /* @__PURE__ */ (0, R.jsx)(P, { id: "step.personalInfo.verifyingTitle" })
		}), /* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-loading-screen__message-subhead",
			children: /* @__PURE__ */ (0, R.jsx)(P, { id: "step.personalInfo.verifyingSubtitle" })
		})]
	});
}
//#endregion
//#region src/components/LoadingScreen/LoadingScreenComponent.tsx
var zt = ({ step: e }) => /* @__PURE__ */ (0, R.jsxs)("div", {
	className: "sid-loading-screen",
	children: [/* @__PURE__ */ (0, R.jsx)(Lt, {}), e && /* @__PURE__ */ (0, R.jsx)(Rt, { step: e })]
}), Bt = ({ verificationService: e, linkText: t }) => {
	let { segment: n } = e.verificationResponse, { programId: r, programTheme: i } = e;
	if (n) {
		let a = be(i, n, r, b(e.viewModel), e.verificationResponse);
		return /* @__PURE__ */ (0, R.jsx)(Te, {
			className: "sid-faq sid-link",
			href: a,
			children: t || /* @__PURE__ */ (0, R.jsx)(F, {
				id: "getHelp",
				defaultMessage: "Get help"
			})
		});
	}
	return null;
}, Vt = /* @__PURE__ */ (0, R.jsx)(F, {
	id: "poweredBy",
	defaultMessage: "Verification services powered by SheerID."
}), Ht = ({ verificationService: e, isCentered: t, variant: n = "default", hideFaqLink: r = !1 }) => {
	switch (n) {
		case "poweredby": return /* @__PURE__ */ (0, R.jsxs)("div", {
			className: "sid-footer__powered-by-container-experiment",
			children: [/* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-footer__powered-by_powerby-experiment",
				children: Vt
			}), !r && /* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-footer__powered-by_powerby-experiment",
				children: /* @__PURE__ */ (0, R.jsx)(Bt, { verificationService: e })
			})]
		});
		case "verificationby": return /* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-footer__powered-by-container--stacked sid-l-horz-center sid-footer__powered-by-experiment",
			children: /* @__PURE__ */ (0, R.jsxs)("div", {
				className: "sid-footer__powered-by-verificationby-experiment",
				children: [/* @__PURE__ */ (0, R.jsx)("div", {
					className: "sid-footer__powered-by-icon-experiment",
					children: /* @__PURE__ */ (0, R.jsx)("img", {
						alt: "",
						src: "https://com-sheerid-resources.s3.us-east-1.amazonaws.com/common/images/2018/icons/sheerid_logo.svg"
					})
				}), Vt]
			})
		});
		default: return /* @__PURE__ */ (0, R.jsxs)("div", {
			className: t ? "sid-footer__powered-by-container--stacked sid-l-horz-center" : "sid-footer__powered-by-container",
			children: [/* @__PURE__ */ (0, R.jsx)("div", {
				className: t ? "sid-footer__powered-by--stacked sid-l-horz-center" : "sid-footer__powered-by",
				children: Vt
			}), !r && /* @__PURE__ */ (0, R.jsxs)("div", {
				className: t ? "sid-l-space-top-sm" : "",
				children: ["\xA0", /* @__PURE__ */ (0, R.jsx)(Bt, { verificationService: e })]
			})]
		});
	}
}, Ut = (e, t) => {
	let n = I.useRef(null);
	function r() {
		clearInterval(n.current);
	}
	return I.useEffect(() => (n.current = setInterval(e, t), () => r()), [e, t]), r;
}, Wt = ({ stepName: e, messages: t, logo: n, cancelSingleSignOn: r, cancelButtonType: i = qt.PRIMARY }) => {
	let a = bt(e);
	return /* @__PURE__ */ (0, R.jsxs)("div", {
		className: "sid-header sid-l-horz-center",
		children: [
			/* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-pending-logo-container sid-l-horz-center",
				children: n
			}),
			/* @__PURE__ */ (0, R.jsx)(xt, {
				align: "center",
				children: t.title
			}),
			/* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-header__subtitle-one",
				children: t.subtitle
			}),
			t?.subtitle2 && /* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-xl" }),
			/* @__PURE__ */ (0, R.jsxs)("div", {
				className: "sid-header__subtitle-two sid-h-small-text sid-l-space-top-md",
				children: [t?.subtitle2 && t.subtitle2, /* @__PURE__ */ (0, R.jsx)("div", {
					className: `sid-form-region sid-${a}-pending-submit sid-submit-wrapper sid-l-space-top-md`,
					children: /* @__PURE__ */ (0, R.jsx)("button", {
						onClick: r,
						type: "submit",
						className: `sid-btn sid-${a}-pending-submit-btn ${i === qt.SECONDARY ? "sid-btn-light" : "sid-btn--dark"} sid-l-full-width`,
						"aria-label": "submit",
						children: t.cancel
					})
				})]
			}),
			t?.subtitle2 ? /* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-xl" }) : /* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-lg" })
		]
	});
}, Gt = ({ stepName: e, messages: t, logo: n, cancelSingleSignOn: r, cancelButtonType: i = qt.PRIMARY }) => /* @__PURE__ */ (0, R.jsx)(Wt, {
	messages: t,
	stepName: e,
	logo: n,
	cancelSingleSignOn: r,
	cancelButtonType: i
}), Kt = ({ messages: e, verificationService: t, updateViewModelAndOpenLoginTab: n, dashedStepName: r }) => {
	let i = mt("hc-my-sheer-id-theme-builder");
	return /* @__PURE__ */ (0, R.jsxs)("div", {
		className: "sid-header sid-l-horz-center",
		children: [
			/* @__PURE__ */ (0, R.jsx)("div", {
				className: `sid-${r}-logo-container sid-l-horz-center`,
				children: /* @__PURE__ */ (0, R.jsx)(yt, {
					verificationService: t,
					fallbackLogo: !i && /* @__PURE__ */ (0, R.jsx)("img", {
						className: `sid-${r}-logo-default sid-l-lead-image`,
						alt: "",
						src: "https://assets-resources.sheerid.com/common/images/2018/icons/sso-step.svg"
					})
				})
			}),
			/* @__PURE__ */ (0, R.jsx)(xt, {
				align: "center",
				children: e.title
			}),
			/* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-header__subtitle-one",
				children: e.subtitle
			}),
			/* @__PURE__ */ (0, R.jsx)("div", {
				className: `sid-form-region sid-${r}-submit sid-submit-wrapper sid-l-space-top-md`,
				children: /* @__PURE__ */ (0, R.jsx)("button", {
					id: `sid-submit-btn-${r}`,
					onClick: () => n("isSingleSignOnActive", !0),
					type: "submit",
					className: `sid-btn sid-${r}-submit-btn sid-btn--dark sid-l-full-width`,
					children: e.login
				})
			}),
			/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-lg" })
		]
	});
}, qt = /* @__PURE__ */ function(e) {
	return e.PRIMARY = "primary", e.SECONDARY = "secondary", e;
}({}), Jt = ({ verificationService: e, stepName: t, messages: r, cancelButtonType: i = "primary" }) => {
	let { programId: a } = e, o = e.viewModel, s = e.previousViewModel || void 0, c = e.verificationResponse, l = e.previousVerificationResponse || void 0, { verificationId: d, locale: f } = e.verificationResponse, p = Ie(), m = bt(t), g = mt("hc-my-sheer-id-theme-builder"), _, v = /* @__PURE__ */ (0, R.jsx)(yt, {
		verificationService: e,
		fallbackLogo: !g && /* @__PURE__ */ (0, R.jsx)("img", {
			className: `sid-${m}-logo-default sid-l-lead-image`,
			alt: "",
			src: "https://assets-resources.sheerid.com/common/images/2018/icons/doc-pending.svg"
		})
	}), y = () => setTimeout(() => {
		e.fetchExistingVerificationRequest(a, d, l, s);
	}, 1e3), b = (t, n) => {
		let r = u(o, (e) => {
			e[t] = n;
		});
		e.updateViewModel(r);
	}, S = () => {
		h(n.SSO_CANCEL_CLICKED, {
			programId: a,
			locale: f,
			verificationId: d
		}), _t();
		let r = u(o, () => {});
		M.info("SingleSignOnComponent submitting cancel request"), clearTimeout(_), e.submitStep(t, r, e.verificationResponse);
	}, C = (e, t) => {
		h(n.SSO_SIGN_IN_CLICKED, {
			programId: a,
			locale: f,
			verificationId: d
		}), b(e, t), w();
	}, w = () => {
		let e = t === N.sso ? Oe(c.loginUrl) : c.loginUrl;
		x(e) ? (gt(window.open(e, "_blank")), ht().focus()) : M.error("Invalid loginUrl - must be an absolute http(s) URL. Not opening the login tab.", "sso loginUrl");
	};
	return o.isSingleSignOnActive && !p && (_ = y()), !o.countryChoice && s && s.countryChoice && b("countryChoice", s.countryChoice), /* @__PURE__ */ (0, R.jsxs)("div", {
		id: `sid-step-${m}`,
		className: `sid-${m}-container sid-l-container`,
		"data-testid": `sid-step-${m}`,
		children: [/* @__PURE__ */ (0, R.jsx)("div", {
			role: "main",
			children: o.isSingleSignOnActive ? /* @__PURE__ */ (0, R.jsx)(Gt, {
				stepName: t,
				messages: r,
				logo: v,
				cancelSingleSignOn: S,
				cancelButtonType: i
			}) : /* @__PURE__ */ (0, R.jsx)(Kt, {
				verificationService: e,
				messages: r,
				updateViewModelAndOpenLoginTab: C,
				dashedStepName: m
			})
		}), /* @__PURE__ */ (0, R.jsx)(ot, { verificationService: e })]
	});
}, Yt = {
	title: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.sso.title",
		defaultMessage: "Verify using your school credentials",
		tagName: "h1"
	}),
	subtitle: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.sso.subtitle",
		defaultMessage: "Please sign in to your school's web portal. It will open in a new tab."
	}),
	login: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.sso.login",
		defaultMessage: "Sign in to my school"
	}),
	cancel: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.sso.cancel",
		defaultMessage: "Upload Proof of Enrollment"
	}),
	subtitle2: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.sso.subtitle2",
		defaultMessage: "Can't sign in to your school?"
	})
}, Xt = ({ verificationService: e }) => /* @__PURE__ */ (0, R.jsx)(Jt, {
	verificationService: e,
	stepName: N.sso,
	messages: Yt
}), Zt = ({ logo: e }) => /* @__PURE__ */ (0, R.jsxs)("div", {
	className: "sid-header sid-l-horz-center",
	"data-testid": "sid-review-pending",
	children: [
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-l-horz-center",
			children: e
		}),
		/* @__PURE__ */ (0, R.jsx)(xt, {
			align: "center",
			children: /* @__PURE__ */ (0, R.jsx)(F, {
				id: "step.pending.titleReview",
				defaultMessage: "Reviewing",
				tagName: "h1"
			})
		}),
		/* @__PURE__ */ (0, R.jsx)("div", { children: /* @__PURE__ */ (0, R.jsx)(F, {
			id: "step.pending.uploadedDocument",
			defaultMessage: "Your document was uploaded successfully and is being reviewed."
		}) }),
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-header__subtitle-one sid-l-space-top-md",
			children: /* @__PURE__ */ (0, R.jsx)(P, { id: "step.pending.turnaroundTime" })
		}),
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-header__subtitle-two sid-l-space-top-md",
			children: /* @__PURE__ */ (0, R.jsx)(F, {
				id: "step.pending.subtitle2",
				defaultMessage: "Wait here or let us notify you of the outcome."
			})
		}),
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-header__subtitle-three sid-l-space-top-md",
			children: /* @__PURE__ */ (0, R.jsx)(F, {
				id: "step.pending.subtitle3",
				defaultMessage: "You will be contacted via email."
			})
		}),
		/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-xl" })
	]
}), Qt = ({ logo: e }) => /* @__PURE__ */ (0, R.jsxs)("div", {
	className: "sid-header sid-l-horz-center",
	"data-testid": "sid-review-pending",
	children: [
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-l-horz-center",
			children: e
		}),
		/* @__PURE__ */ (0, R.jsx)(xt, {
			align: "center",
			children: /* @__PURE__ */ (0, R.jsx)(F, {
				id: "step.pending.idCheckLoop.title",
				defaultMessage: "We're reviewing your documents",
				tagName: "h1"
			})
		}),
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-header__subtitle-one",
			children: /* @__PURE__ */ (0, R.jsx)(F, {
				id: "step.pending.idCheckLoop.subtitle",
				defaultMessage: "Hold tight, turnaround time is typically a few minutes or less."
			})
		}),
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-header__subtitle-two sid-l-space-top-md sid-h-bold-text",
			children: /* @__PURE__ */ (0, R.jsx)(F, {
				id: "step.pending.idCheckLoop.subtitle2",
				defaultMessage: "We'll send you an email when we're finished reviewing."
			})
		}),
		/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-xl" })
	]
}), $t = { [xe.SIGNZY]: {
	title: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.thirdPartyLoop.signzy.title",
		tagName: "h1",
		defaultMessage: "Verify using DigiLocker"
	}),
	subtitle: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.thirdPartyLoop.signzy.subtitle",
		defaultMessage: "Verify using your DigiLocker login information"
	}),
	login: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.thirdPartyLoop.signzy.login",
		defaultMessage: "Sign in to DigiLocker"
	}),
	cancel: /* @__PURE__ */ (0, R.jsx)(F, {
		id: "step.thirdPartyLoop.signzy.cancel",
		defaultMessage: "Upload Proof of Identity"
	})
} }, en = ({ logo: e, isStepRoot: t = !1 }) => {
	let n = /* @__PURE__ */ (0, R.jsxs)("div", {
		className: "sid-header sid-l-horz-center",
		children: [
			/* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-error-logo-container sid-l-horz-center",
				children: e
			}),
			/* @__PURE__ */ (0, R.jsx)(xt, {
				align: "center",
				children: /* @__PURE__ */ (0, R.jsx)(F, {
					id: "error",
					tagName: "h1"
				})
			}),
			/* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-header__subtitle sid-l-horz-center sid-l-space-top-md",
				children: /* @__PURE__ */ (0, R.jsx)("div", {
					className: "sid-error-msg sid-l-horz-center",
					children: /* @__PURE__ */ (0, R.jsx)(F, {
						id: "step.thirdPartyLoop.error",
						defaultMessage: "Provider not supported"
					})
				})
			})
		]
	});
	return /* @__PURE__ */ (0, R.jsx)("div", {
		id: "sid-step-third-party-loop",
		className: "sid-step-third-party-loop-container sid-l-container",
		"data-testid": "sid-step-third-party-loop-error",
		children: t ? /* @__PURE__ */ (0, R.jsx)("div", {
			role: "main",
			children: n
		}) : n
	});
}, tn = ({ verificationService: e }) => {
	let t = $t[e.verificationResponse.thirdPartyLoopProvider] || void 0, n = mt("hc-my-sheer-id-theme-builder");
	return t ? /* @__PURE__ */ (0, R.jsx)(Jt, {
		verificationService: e,
		stepName: N.thirdPartyLoop,
		messages: t,
		cancelButtonType: qt.SECONDARY
	}) : /* @__PURE__ */ (0, R.jsx)(en, {
		isStepRoot: !0,
		logo: /* @__PURE__ */ (0, R.jsx)(yt, {
			verificationService: e,
			fallbackLogo: !n && /* @__PURE__ */ (0, R.jsx)("img", {
				className: "sid-error-logo sid-l-lead-image",
				alt: "",
				src: "https://assets-resources.sheerid.com/common/images/2018/icons/circle-exclamation.svg"
			})
		})
	});
}, nn = ({ logo: e, verificationLastResponse: t, cancelThirdPartyLoop: n, isMockingPreviousStepThirdPartyLoop: r }) => {
	let i = $t[r ? Re(y) : t?.thirdPartyLoopProvider] || void 0;
	return i ? /* @__PURE__ */ (0, R.jsx)(Gt, {
		stepName: N.thirdPartyLoop,
		messages: i,
		logo: e,
		cancelSingleSignOn: n,
		cancelButtonType: qt.SECONDARY
	}) : /* @__PURE__ */ (0, R.jsx)(en, { logo: e });
}, rn = 5e3, an = 2e4, on = 2e4, sn = 2e3, cn = ({ verificationService: e }) => {
	let { programId: t } = e, { viewModel: n } = e, r = e.previousViewModel || void 0, i = e.verificationResponse.lastResponse || e.previousVerificationResponse || void 0, { verificationId: a } = e.verificationResponse, o = Ie(), s = Le() && Le() === N.sso, c = Le() && Le() === N.thirdPartyLoop, l = Le() && Le() === N.idCheckLoop, d = mt("hc-my-sheer-id-theme-builder"), f = () => i?.currentStep === N.sso, p = () => i?.currentStep === N.thirdPartyLoop, m = () => i?.currentStep === N.idCheckLoop, h = f() || p() || s || c, g = m() || l, _ = !h && !g, [v, y] = I.useState(() => h ? sn : g ? on : rn);
	I.useEffect(() => {
		if (!_) return;
		let e = setTimeout(() => y(on), an);
		return () => clearTimeout(e);
	}, [_]);
	let b = !o && Ut(() => {
		e.fetchExistingVerificationRequest(t, a, i, r, !1);
	}, v), x = (t) => {
		let r = u(n, () => {});
		M.info("StepSingleSignOnComponent submitting cancel request, step:", t), b(), _t(), e.submitStep(t, r, i);
	}, S = /* @__PURE__ */ (0, R.jsx)(yt, {
		verificationService: e,
		fallbackLogo: !d && /* @__PURE__ */ (0, R.jsx)("img", {
			className: "sid-l-lead-image",
			alt: "",
			src: "https://assets-resources.sheerid.com/common/images/2018/icons/doc-pending.svg"
		})
	});
	return /* @__PURE__ */ (0, R.jsxs)("div", {
		id: "sid-step-pending",
		className: "sid-l-container",
		children: [/* @__PURE__ */ (0, R.jsx)("div", {
			role: "main",
			children: (() => {
				let e = f() || s, t = p() || c, n = m() || l;
				return e ? /* @__PURE__ */ (0, R.jsx)(Gt, {
					stepName: N.sso,
					messages: Yt,
					logo: S,
					cancelSingleSignOn: () => x(N.sso)
				}) : t ? /* @__PURE__ */ (0, R.jsx)(nn, {
					logo: S,
					cancelThirdPartyLoop: () => x(N.thirdPartyLoop),
					verificationLastResponse: i,
					isMockingPreviousStepThirdPartyLoop: c
				}) : n ? /* @__PURE__ */ (0, R.jsx)(Qt, { logo: S }) : /* @__PURE__ */ (0, R.jsx)(Zt, { logo: S });
			})()
		}), g ? /* @__PURE__ */ (0, R.jsx)(Ht, {
			verificationService: e,
			isCentered: !0
		}) : /* @__PURE__ */ (0, R.jsxs)(ot, {
			verificationService: e,
			children: [/* @__PURE__ */ (0, R.jsx)("div", {}), " "]
		})]
	});
}, ln = () => {
	let e = pe(), t = ye(), n = ue(), r = E(() => n.segment), i = I.useCallback(() => {
		if (window.self !== window.top) {
			let e = new URL(window.location.href);
			e.searchParams.delete("verificationId"), window.location.replace(e);
		} else (async () => {
			$e(e)(), await Ge(e)(t, r, void 0, void 0, !0);
		})();
	}, [
		e,
		t,
		r
	]);
	return /* @__PURE__ */ (0, R.jsx)("button", {
		type: "button",
		className: "sid-btn sid-btn-light sid-btn__try-again",
		onClick: i,
		onKeyPress: i,
		children: /* @__PURE__ */ (0, R.jsx)(P, { id: "tryAgain" })
	});
}, un = ({ allowReset: e = !0 }) => {
	let t = ve()?.tryAgainButton;
	switch (t?.mode) {
		case "RESET": return e ? /* @__PURE__ */ (0, R.jsx)(ln, {}) : null;
		case "REDIRECT": return x(t.url) ? /* @__PURE__ */ (0, R.jsx)(Te, {
			href: t.url,
			target: "_top",
			className: "sid-btn sid-btn-light sid-btn__try-again",
			children: /* @__PURE__ */ (0, R.jsx)(P, { id: "tryAgain" })
		}) : (M.error("Invalid tryAgainButton redirect url - must be an absolute http(s) URL."), null);
		default: return null;
	}
}, dn = {
	NONE: "none",
	RESET: "reset",
	POSTMESSAGE: "postMessage",
	REDIRECT: "redirect"
}, fn = () => {
	let e = ue(), t = () => Me({
		action: "tryAgain",
		verificationResponse: e
	});
	return /* @__PURE__ */ (0, R.jsx)("button", {
		type: "button",
		className: "sid-btn sid-btn-light sid-btn__try-again",
		onClick: t,
		onKeyPress: t,
		children: /* @__PURE__ */ (0, R.jsx)(P, { id: "tryAgain" })
	});
}, pn = ({ redirectUrl: e, target: t = "_blank" }) => /* @__PURE__ */ (0, R.jsx)(Te, {
	target: t,
	href: e.toString(),
	className: "sid-btn sid-btn--dark",
	children: /* @__PURE__ */ (0, R.jsx)(P, { id: "seeOtherOffers" })
}), mn = (e) => {
	if (!(typeof e == "object" && "type" in e && Object.values(dn).includes(e.type))) throw RangeError("Invalid tryAgainAction option type - using default TryAgainButton.");
}, hn = ({ allowReset: e = !0 }) => {
	let t = C("tryAgainAction");
	if (!e && t?.type === dn.RESET) return null;
	try {
		switch (mn(t), t.type) {
			case dn.NONE: return null;
			case dn.POSTMESSAGE: return window.self === window.top ? (M.error(`Invalid tryAgainAction option type "${t.type}" - page must be embedded in an iframe.`), null) : /* @__PURE__ */ (0, R.jsx)(fn, {});
			case dn.REDIRECT:
				if (!x(t.url)) throw RangeError("Invalid tryAgainAction redirect url - must be an absolute http(s) URL. Using default TryAgainButton.");
				return /* @__PURE__ */ (0, R.jsx)(pn, {
					redirectUrl: t.url,
					target: t.target
				});
			case dn.RESET: return /* @__PURE__ */ (0, R.jsx)(ln, {});
			default: throw RangeError("Invalid tryAgainAction option type - using default TryAgainButton.");
		}
	} catch (e) {
		return M.error(e.message), /* @__PURE__ */ (0, R.jsx)(ln, {});
	}
}, gn = ({ allowReset: e = !0 }) => mt("hc-my-sheer-id-theme-builder") === !0 ? /* @__PURE__ */ (0, R.jsx)(un, { allowReset: e }) : /* @__PURE__ */ (0, R.jsx)(hn, { allowReset: e }), _n = [
	"docReviewLimitExceeded",
	"verificationLimitExceeded",
	"fraudRulesReject"
], vn = ({ errorIds: e }) => {
	let t = ce(), n = e[0], r = t?.[`step.error.errorId.${n}.title`] ? `step.error.errorId.${n}.title` : "step.error.title";
	return /* @__PURE__ */ (0, R.jsx)(xt, {
		align: "center",
		children: /* @__PURE__ */ (0, R.jsx)("h1", { children: /* @__PURE__ */ (0, R.jsx)(P, { id: r }) })
	});
}, yn = ({ errorIds: e, errorDetailId: t }) => {
	let n = /* @__PURE__ */ new Map();
	return t ? n.set(t, `errorDetailId.${t}`) : e?.forEach((e) => n.set(e, `errorId.${e}`)), n.size > 0 ? /* @__PURE__ */ (0, R.jsx)("p", { children: Array.from(n).map(([e, t]) => /* @__PURE__ */ (0, R.jsx)(P, { id: t }, t)) }) : null;
}, bn = ({ errorIds: e }) => {
	let t = ce(), n = `step.error.errorId.${e[0]}.note`;
	return t?.[n] ? /* @__PURE__ */ (0, R.jsx)("p", {
		className: "sid-error-note sid-h-small-text",
		children: /* @__PURE__ */ (0, R.jsx)(P, { id: n })
	}) : null;
}, xn = ({ verificationService: t, errorIds: n, redirectUrl: r }) => {
	let i = ce();
	if (n.includes("unauthorizedAccountStatus")) {
		let n = E(() => t.programTheme.config.brandInfo.faqUrl);
		return n ? /* @__PURE__ */ (0, R.jsx)(Te, {
			href: n,
			onClick: () => e(N.error, n),
			className: "sid-btn sid-faq-btn sid-btn-light",
			children: /* @__PURE__ */ (0, R.jsx)(P, { id: "step.error.errorId.unauthorizedAccountStatus.buttonText" })
		}) : null;
	}
	if (n.includes("verificationLimitExceeded")) return null;
	if (n.includes("missingRequiredMetadata") || n.includes("missingRequiredExternalId")) return /* @__PURE__ */ (0, R.jsx)(gn, { allowReset: !1 });
	let a = n[0];
	return i?.[`step.error.errorId.${a}.buttonText`] && x(r) ? /* @__PURE__ */ (0, R.jsx)(Te, {
		href: r,
		onClick: () => e(N.error, r),
		className: "sid-btn sid-error-btn sid-btn-light",
		children: /* @__PURE__ */ (0, R.jsx)(P, { id: `step.error.errorId.${a}.buttonText` })
	}) : /* @__PURE__ */ (0, R.jsx)(gn, {});
}, Sn = ({ verificationService: e, errorId: t }) => {
	let { errorIds: n, redirectUrl: r, errorDetailId: i } = e.verificationResponse, a = mt("hc-my-sheer-id-theme-builder"), o = /* @__PURE__ */ new Set();
	t && o.add(t), Array.isArray(n) && n.forEach((e) => o.add(e));
	let s = Array.from(o), c = s.some((e) => _n.includes(e));
	return /* @__PURE__ */ (0, R.jsxs)("div", {
		id: "sid-step-error",
		className: "sid-error-container sid-l-container",
		children: [/* @__PURE__ */ (0, R.jsxs)("div", {
			className: "sid-header sid-l-horz-center",
			role: "banner",
			children: [
				/* @__PURE__ */ (0, R.jsx)("div", {
					className: "sid-error-logo-container sid-l-horz-center",
					children: /* @__PURE__ */ (0, R.jsx)(yt, {
						verificationService: e,
						fallbackLogo: !a && /* @__PURE__ */ (0, R.jsx)("img", {
							className: "sid-error-logo sid-l-lead-image",
							alt: "",
							src: "https://assets-resources.sheerid.com/common/images/2018/icons/circle-exclamation.svg"
						})
					})
				}),
				/* @__PURE__ */ (0, R.jsx)(vn, { errorIds: s }),
				/* @__PURE__ */ (0, R.jsxs)("div", {
					className: "sid-header__subtitle sid-l-horz-center sid-l-space-top-md",
					children: [
						/* @__PURE__ */ (0, R.jsxs)("div", {
							className: "sid-error-msg sid-l-horz-center",
							children: [/* @__PURE__ */ (0, R.jsx)(yn, {
								errorIds: s,
								errorDetailId: i
							}), /* @__PURE__ */ (0, R.jsx)(bn, { errorIds: s })]
						}),
						c && /* @__PURE__ */ (0, R.jsx)("p", {
							className: "sid-error-contact-support sid-l-space-top-md",
							children: /* @__PURE__ */ (0, R.jsx)(P, { id: "contactSupport" })
						}),
						/* @__PURE__ */ (0, R.jsx)("div", {
							className: "sid-l-space-top-lg sid-error-button-container sid-l-horz-center",
							children: /* @__PURE__ */ (0, R.jsx)(xn, {
								verificationService: e,
								errorIds: s,
								redirectUrl: r
							})
						})
					]
				})
			]
		}), /* @__PURE__ */ (0, R.jsx)("div", {
			className: "sid-footer sid-powered-by-container sid-l-horz-center sid-l-space-top-xl sid-h-small-text",
			children: /* @__PURE__ */ (0, R.jsx)(Ht, {
				verificationService: e,
				isCentered: !0,
				hideFaqLink: c
			})
		})]
	});
}, Cn = {
	StepPendingComponent: cn,
	StepErrorComponent: Sn,
	StepStudentPersonalInfoComponent: I.lazy(() => import("./chunk/StepStudentPersonalInfo-BPK-LlUA.js")),
	StepOverrideComponent: I.lazy(() => import("./chunk/StepOverrideComponent-a7MZBWOX.js")),
	StepAgePersonalInfoComponent: I.lazy(() => import("./chunk/StepAgePersonalInfo-DM3RIy0W.js")),
	StepSeniorPersonalInfoComponent: I.lazy(() => import("./chunk/StepAgePersonalInfo-DM3RIy0W.js")),
	StepCollectMilitaryPersonalInfoComponent: I.lazy(() => import("./chunk/StepCollectMilitaryPersonalInfoComponent-CzNRN3Xe.js")),
	StepCollectMilitaryStatusComponent: I.lazy(() => import("./chunk/StepCollectMilitaryPersonalInfoComponent-CzNRN3Xe.js")),
	StepActiveMilitaryPersonalInfoComponent: I.lazy(() => import("./chunk/StepCollectMilitaryPersonalInfoComponent-CzNRN3Xe.js")),
	StepInactiveMilitaryPersonalInfoComponent: I.lazy(() => import("./chunk/StepCollectMilitaryPersonalInfoComponent-CzNRN3Xe.js")),
	StepDriverLicensePersonalInfoComponent: I.lazy(() => import("./chunk/StepDriverLicensePersonalInfoComponent-qdiAUlt4.js")),
	StepEmploymentPersonalInfoComponent: I.lazy(() => import("./chunk/StepEmploymentPersonalInfo-DOyMs2Qo.js")),
	StepFirstResponderPersonalInfoComponent: I.lazy(() => import("./chunk/StepFirstResponderPersonalInfo-DmZDGEQH.js")),
	StepGeneralIdentityPersonalInfoComponent: I.lazy(() => import("./chunk/StepGeneralIdentityPersonalInfoComponent-IMK0mg29.js")),
	StepHybridIdentityPersonalInfoComponent: I.lazy(() => import("./chunk/StepHybridIdentityPersonalInfoComponent-DaiLRsqn.js")),
	StepIDCheckLoopComponent: I.lazy(() => import("./chunk/StepIDCheckLoop-C3nS-yR9.js")),
	StepLicensedProfessionalPersonalInfoComponent: I.lazy(() => import("./chunk/StepLicensedProfessionalPersonalInfo-CbjaKxss.js")),
	StepLowIncomePersonalInfoComponent: I.lazy(() => import("./chunk/StepLowIncomePersonalInfo-9M85JGac.js")),
	StepMedicalProfessionalPersonalInfoComponent: I.lazy(() => import("./chunk/StepMedicalProfessionalPersonalInfo-BLJ4jb5l.js")),
	StepMemberPersonalInfoComponent: I.lazy(() => import("./chunk/StepMemberPersonalInfo-BjpgjmuU.js")),
	StepConsolationComponent: I.lazy(() => import("./chunk/StepConsolation-D-w4FO7u.js")),
	StepDocUploadComponent: I.lazy(() => import("./chunk/StepDocUpload-Bx3jJa8j.js")),
	StepEmailLoopComponent: I.lazy(() => import("./chunk/StepEmailLoop-C2xCiZnk.js")),
	StepPendingEmailLoopComponent: I.lazy(() => import("./chunk/EmailLoopPending-Bm9JVKMA.js").then((e) => e.n)),
	StepMoverPersonalInfoComponent: I.lazy(() => import("./chunk/StepMoverPersonalInfo-CiX33mlx.js")),
	StepSMSLoopComponent: I.lazy(() => import("./chunk/StepSMSLoop-CrThnNky.js")),
	StepSocialSecurity: I.lazy(() => import("./chunk/StepSocialSecurityNumber-Cfjibvue.js")),
	StepSSOComponent: I.lazy(() => import("./chunk/StepSSO-Bx1gQq5b.js")),
	StepSuccessComponent: I.lazy(() => import("./chunk/StepSuccess-BUb1VlB5.js")),
	StepTeacherPersonalInfoComponent: I.lazy(() => import("./chunk/StepTeacherPersonalInfo-C3pDBFEo.js")),
	StepCompleteAuthentication: I.lazy(() => import("./chunk/StepCompleteAuthentication-CK8SYf3r.js")),
	StepCollectIdentifierComponent: I.lazy(() => import("./chunk/StepCollectIdentifier-CQkT3hwl.js")),
	StepCollectPersonalInfo: I.lazy(() => import("./chunk/StepCollectPersonalInfo-CXieFKCP.js")),
	StepThirdPartyLoopComponent: I.lazy(() => import("./chunk/StepThirdPartyLoop-BFizJiyZ.js"))
}, B = (e) => (M.info("getComponent", e), Ft(e) || Cn[e]), wn = () => /* @__PURE__ */ (0, R.jsx)(zt, {}), Tn = ({ stepToLoad: e, verificationService: t }) => {
	M.info(`LoadStepComponent: rendering step: ${e}`);
	let r;
	switch ((0, I.useEffect)(() => {
		try {
			performance.mark(c.INITIAL_STEP_LOAD);
		} catch {}
	}, []), I.useEffect(() => {
		if (!["pending", "error"].includes(e)) try {
			performance.mark(n.STEP_SEEN), m({
				eventName: n.STEP_SEEN,
				params: { step: e }
			});
		} catch (e) {
			M.error(e);
		}
	}, [e]), e) {
		case "collectPersonalInfo":
			r = B("StepCollectPersonalInfo");
			break;
		case "collectStudentPersonalInfo":
			r = B("StepStudentPersonalInfoComponent");
			break;
		case "collectSeniorPersonalInfo":
			r = B("StepSeniorPersonalInfoComponent");
			break;
		case "collectAgePersonalInfo":
			r = B("StepAgePersonalInfoComponent");
			break;
		case "collectTeacherPersonalInfo":
			r = B("StepTeacherPersonalInfoComponent");
			break;
		case "collectMemberPersonalInfo":
			r = B("StepMemberPersonalInfoComponent");
			break;
		case "collectMilitaryStatus":
			r = B("StepCollectMilitaryStatusComponent");
			break;
		case "collectActiveMilitaryPersonalInfo":
			r = B("StepActiveMilitaryPersonalInfoComponent");
			break;
		case "collectInactiveMilitaryPersonalInfo":
			r = B("StepInactiveMilitaryPersonalInfoComponent");
			break;
		case "collectMilitaryPersonalInfo":
			r = B("StepCollectMilitaryPersonalInfoComponent");
			break;
		case "collectFirstResponderPersonalInfo":
			r = B("StepFirstResponderPersonalInfoComponent");
			break;
		case "collectMedicalProfessionalPersonalInfo":
			r = B("StepMedicalProfessionalPersonalInfoComponent");
			break;
		case "collectEmployeePersonalInfo":
			r = B("StepEmploymentPersonalInfoComponent");
			break;
		case "collectDriverLicensePersonalInfo":
			r = B("StepDriverLicensePersonalInfoComponent");
			break;
		case "collectGeneralIdentityPersonalInfo":
			r = B("StepGeneralIdentityPersonalInfoComponent");
			break;
		case "collectHybridIdentityPersonalInfo":
			r = B("StepHybridIdentityPersonalInfoComponent");
			break;
		case "collectLicensedProfessionalPersonalInfo":
			r = B("StepLicensedProfessionalPersonalInfoComponent");
			break;
		case "collectMoverPersonalInfo":
			r = B("StepMoverPersonalInfoComponent");
			break;
		case "collectLowIncomePersonalInfo":
			r = B("StepLowIncomePersonalInfoComponent");
			break;
		case "collectSocialSecurityNumber":
			r = B("StepSocialSecurity");
			break;
		case "success":
			r = B("StepSuccessComponent");
			break;
		case "consolation":
			r = B("StepConsolationComponent");
			break;
		case "override":
			r = B("StepOverrideComponent");
			break;
		case "docUpload":
			r = B("StepDocUploadComponent");
			break;
		case "pending":
			r = B("StepPendingComponent");
			break;
		case "sso":
			r = B("StepSSOComponent");
			break;
		case "thirdPartyLoop":
			r = B("StepThirdPartyLoopComponent");
			break;
		case "smsLoop":
			r = B("StepSMSLoopComponent");
			break;
		case "emailLoop":
			r = B("StepEmailLoopComponent");
			break;
		case "idCheckLoop":
			r = B("StepIDCheckLoopComponent");
			break;
		case "collectIdentifier":
			r = B("StepCollectIdentifierComponent");
			break;
		case "completeAuthentication":
			r = B("StepCompleteAuthentication");
			break;
		case "missingRequiredMetadata": return r = B("StepErrorComponent"), /* @__PURE__ */ (0, R.jsx)(r, {
			verificationService: t,
			errorId: "missingRequiredMetadata"
		});
		case "missingRequiredExternalId": return r = B("StepErrorComponent"), /* @__PURE__ */ (0, R.jsx)(r, {
			verificationService: t,
			errorId: "missingRequiredExternalId"
		});
		case "error":
			r = B("StepErrorComponent");
			break;
		case "cancelDocUpload":
		case "cancelEmailLoop":
		case "cancelSocialSecurityNumber":
		case "docReviewLimitExceeded":
		case "emailLoopCollectOrganizationEmail": return M.error("Attempted to load unexpected step", e), /* @__PURE__ */ (0, R.jsx)(Sn, {
			verificationService: t,
			errorId: "invalidStep"
		});
		default: return M.error("Unable to load step", e), /* @__PURE__ */ (0, R.jsx)(Sn, {
			verificationService: t,
			errorId: "invalidStep"
		});
	}
	return /* @__PURE__ */ (0, R.jsx)(I.Suspense, {
		fallback: wn(),
		children: /* @__PURE__ */ (0, R.jsx)(r, { verificationService: t })
	});
}, En = ({ dangerouslySetInnerHTML: e, ...t }) => e ? /* @__PURE__ */ (0, R.jsx)("span", {
	dangerouslySetInnerHTML: e,
	...t
}) : /* @__PURE__ */ (0, R.jsx)(I.Fragment, { ...t }), Dn = (e) => ve()?.isTestMode ? /* @__PURE__ */ (0, R.jsxs)("div", {
	className: "sid-test-mode-flag sid-l-container sid-l-horz-center",
	role: "note",
	children: ["Test Mode", /* @__PURE__ */ (0, R.jsx)(Te, {
		className: "sid-test-mode-flag__link",
		href: "https://developer.sheerid.com/getting-started#test-program",
		"aria-label": "learn more about a sheerid test mode program",
		children: "(learn more)"
	})]
}) : null, On = ({ verificationService: e, title: t, children: n, fallbackLogo: r, classNameIdentifier: i = void 0 }) => /* @__PURE__ */ (0, R.jsxs)("header", {
	className: "sid-header",
	children: [
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: `sid-logo-container sid-l-horz-center ${i ? `sid-${i}-logo-container` : ""}`,
			children: /* @__PURE__ */ (0, R.jsx)(yt, {
				verificationService: e,
				fallbackLogo: r
			})
		}),
		/* @__PURE__ */ (0, R.jsx)("div", {
			className: `sid-header__title sid-l-horz-center ${i ? `sid-${i}-header` : ""}`,
			children: /* @__PURE__ */ (0, R.jsx)("h1", { children: t })
		}),
		n
	]
});
typeof window < "u" && window.document && window.document.createElement;
function V(e, t, { checkForDefaultPrevented: n = !0 } = {}) {
	return function(r) {
		if (e?.(r), n === !1 || !r.defaultPrevented) return t?.(r);
	};
}
//#endregion
//#region ../node_modules/@radix-ui/react-compose-refs/dist/index.mjs
function kn(e, t) {
	if (typeof e == "function") return e(t);
	e != null && (e.current = t);
}
function An(...e) {
	return (t) => {
		let n = !1, r = e.map((e) => {
			let r = kn(e, t);
			return !n && typeof r == "function" && (n = !0), r;
		});
		if (n) return () => {
			for (let t = 0; t < r.length; t++) {
				let n = r[t];
				typeof n == "function" ? n() : kn(e[t], null);
			}
		};
	};
}
function H(...e) {
	return I.useCallback(An(...e), e);
}
//#endregion
//#region ../node_modules/@radix-ui/react-context/dist/index.mjs
function jn(e, t = []) {
	let n = [];
	function r(t, r) {
		let i = I.createContext(r), a = n.length;
		n = [...n, r];
		let o = (t) => {
			let { scope: n, children: r, ...o } = t, s = n?.[e]?.[a] || i, c = I.useMemo(() => o, Object.values(o));
			return /* @__PURE__ */ (0, R.jsx)(s.Provider, {
				value: c,
				children: r
			});
		};
		o.displayName = t + "Provider";
		function s(n, o) {
			let s = o?.[e]?.[a] || i, c = I.useContext(s);
			if (c) return c;
			if (r !== void 0) return r;
			throw Error(`\`${n}\` must be used within \`${t}\``);
		}
		return [o, s];
	}
	let i = () => {
		let t = n.map((e) => I.createContext(e));
		return function(n) {
			let r = n?.[e] || t;
			return I.useMemo(() => ({ [`__scope${e}`]: {
				...n,
				[e]: r
			} }), [n, r]);
		};
	};
	return i.scopeName = e, [r, Mn(i, ...t)];
}
function Mn(...e) {
	let t = e[0];
	if (e.length === 1) return t;
	let n = () => {
		let n = e.map((e) => ({
			useScope: e(),
			scopeName: e.scopeName
		}));
		return function(e) {
			let r = n.reduce((t, { useScope: n, scopeName: r }) => {
				let i = n(e)[`__scope${r}`];
				return {
					...t,
					...i
				};
			}, {});
			return I.useMemo(() => ({ [`__scope${t.scopeName}`]: r }), [r]);
		};
	};
	return n.scopeName = t.scopeName, n;
}
//#endregion
//#region ../node_modules/@radix-ui/react-slot/dist/index.mjs
// @__NO_SIDE_EFFECTS__
function Nn(e) {
	let t = /* @__PURE__ */ Pn(e), n = I.forwardRef((e, n) => {
		let { children: r, ...i } = e, a = I.Children.toArray(r), o = a.find(In);
		if (o) {
			let e = o.props.children, r = a.map((t) => t === o ? I.Children.count(e) > 1 ? I.Children.only(null) : I.isValidElement(e) ? e.props.children : null : t);
			return /* @__PURE__ */ (0, R.jsx)(t, {
				...i,
				ref: n,
				children: I.isValidElement(e) ? I.cloneElement(e, void 0, r) : null
			});
		}
		return /* @__PURE__ */ (0, R.jsx)(t, {
			...i,
			ref: n,
			children: r
		});
	});
	return n.displayName = `${e}.Slot`, n;
}
// @__NO_SIDE_EFFECTS__
function Pn(e) {
	let t = I.forwardRef((e, t) => {
		let { children: n, ...r } = e;
		if (I.isValidElement(n)) {
			let e = Rn(n), i = Ln(r, n.props);
			return n.type !== I.Fragment && (i.ref = t ? An(t, e) : e), I.cloneElement(n, i);
		}
		return I.Children.count(n) > 1 ? I.Children.only(null) : null;
	});
	return t.displayName = `${e}.SlotClone`, t;
}
var Fn = Symbol("radix.slottable");
function In(e) {
	return I.isValidElement(e) && typeof e.type == "function" && "__radixId" in e.type && e.type.__radixId === Fn;
}
function Ln(e, t) {
	let n = { ...t };
	for (let r in t) {
		let i = e[r], a = t[r];
		/^on[A-Z]/.test(r) ? i && a ? n[r] = (...e) => {
			let t = a(...e);
			return i(...e), t;
		} : i && (n[r] = i) : r === "style" ? n[r] = {
			...i,
			...a
		} : r === "className" && (n[r] = [i, a].filter(Boolean).join(" "));
	}
	return {
		...e,
		...n
	};
}
function Rn(e) {
	let t = Object.getOwnPropertyDescriptor(e.props, "ref")?.get, n = t && "isReactWarning" in t && t.isReactWarning;
	return n ? e.ref : (t = Object.getOwnPropertyDescriptor(e, "ref")?.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
//#endregion
//#region ../node_modules/@radix-ui/react-primitive/dist/index.mjs
var U = [
	"a",
	"button",
	"div",
	"form",
	"h2",
	"h3",
	"img",
	"input",
	"label",
	"li",
	"nav",
	"ol",
	"p",
	"select",
	"span",
	"svg",
	"ul"
].reduce((e, t) => {
	let n = /* @__PURE__ */ Nn(`Primitive.${t}`), r = I.forwardRef((e, r) => {
		let { asChild: i, ...a } = e, o = i ? n : t;
		return typeof window < "u" && (window[Symbol.for("radix-ui")] = !0), /* @__PURE__ */ (0, R.jsx)(o, {
			...a,
			ref: r
		});
	});
	return r.displayName = `Primitive.${t}`, {
		...e,
		[t]: r
	};
}, {});
function zn(e, t) {
	e && Tt.flushSync(() => e.dispatchEvent(t));
}
//#endregion
//#region ../node_modules/@radix-ui/react-use-callback-ref/dist/index.mjs
function Bn(e) {
	let t = I.useRef(e);
	return I.useEffect(() => {
		t.current = e;
	}), I.useMemo(() => (...e) => t.current?.(...e), []);
}
//#endregion
//#region ../node_modules/@radix-ui/react-use-escape-keydown/dist/index.mjs
function Vn(e, t = globalThis?.document) {
	let n = Bn(e);
	I.useEffect(() => {
		let e = (e) => {
			e.key === "Escape" && n(e);
		};
		return t.addEventListener("keydown", e, { capture: !0 }), () => t.removeEventListener("keydown", e, { capture: !0 });
	}, [n, t]);
}
//#endregion
//#region ../node_modules/@radix-ui/react-dismissable-layer/dist/index.mjs
var Hn = "DismissableLayer", Un = "dismissableLayer.update", Wn = "dismissableLayer.pointerDownOutside", Gn = "dismissableLayer.focusOutside", Kn, qn = I.createContext({
	layers: /* @__PURE__ */ new Set(),
	layersWithOutsidePointerEventsDisabled: /* @__PURE__ */ new Set(),
	branches: /* @__PURE__ */ new Set()
}), Jn = I.forwardRef((e, t) => {
	let { disableOutsidePointerEvents: n = !1, onEscapeKeyDown: r, onPointerDownOutside: i, onFocusOutside: a, onInteractOutside: o, onDismiss: s, ...c } = e, l = I.useContext(qn), [u, d] = I.useState(null), f = u?.ownerDocument ?? globalThis?.document, [, p] = I.useState({}), m = H(t, (e) => d(e)), h = Array.from(l.layers), [g] = [...l.layersWithOutsidePointerEventsDisabled].slice(-1), _ = h.indexOf(g), v = u ? h.indexOf(u) : -1, y = l.layersWithOutsidePointerEventsDisabled.size > 0, b = v >= _, x = Zn((e) => {
		let t = e.target, n = [...l.branches].some((e) => e.contains(t));
		b && !n && (i?.(e), o?.(e), e.defaultPrevented || s?.());
	}, f), S = Qn((e) => {
		let t = e.target;
		[...l.branches].some((e) => e.contains(t)) || (a?.(e), o?.(e), e.defaultPrevented || s?.());
	}, f);
	return Vn((e) => {
		v === l.layers.size - 1 && (r?.(e), !e.defaultPrevented && s && (e.preventDefault(), s()));
	}, f), I.useEffect(() => {
		if (u) return n && (l.layersWithOutsidePointerEventsDisabled.size === 0 && (Kn = f.body.style.pointerEvents, f.body.style.pointerEvents = "none"), l.layersWithOutsidePointerEventsDisabled.add(u)), l.layers.add(u), $n(), () => {
			n && l.layersWithOutsidePointerEventsDisabled.size === 1 && (f.body.style.pointerEvents = Kn);
		};
	}, [
		u,
		f,
		n,
		l
	]), I.useEffect(() => () => {
		u && (l.layers.delete(u), l.layersWithOutsidePointerEventsDisabled.delete(u), $n());
	}, [u, l]), I.useEffect(() => {
		let e = () => p({});
		return document.addEventListener(Un, e), () => document.removeEventListener(Un, e);
	}, []), /* @__PURE__ */ (0, R.jsx)(U.div, {
		...c,
		ref: m,
		style: {
			pointerEvents: y ? b ? "auto" : "none" : void 0,
			...e.style
		},
		onFocusCapture: V(e.onFocusCapture, S.onFocusCapture),
		onBlurCapture: V(e.onBlurCapture, S.onBlurCapture),
		onPointerDownCapture: V(e.onPointerDownCapture, x.onPointerDownCapture)
	});
});
Jn.displayName = Hn;
var Yn = "DismissableLayerBranch", Xn = I.forwardRef((e, t) => {
	let n = I.useContext(qn), r = I.useRef(null), i = H(t, r);
	return I.useEffect(() => {
		let e = r.current;
		if (e) return n.branches.add(e), () => {
			n.branches.delete(e);
		};
	}, [n.branches]), /* @__PURE__ */ (0, R.jsx)(U.div, {
		...e,
		ref: i
	});
});
Xn.displayName = Yn;
function Zn(e, t = globalThis?.document) {
	let n = Bn(e), r = I.useRef(!1), i = I.useRef(() => {});
	return I.useEffect(() => {
		let e = (e) => {
			if (e.target && !r.current) {
				let r = function() {
					er(Wn, n, a, { discrete: !0 });
				}, a = { originalEvent: e };
				e.pointerType === "touch" ? (t.removeEventListener("click", i.current), i.current = r, t.addEventListener("click", i.current, { once: !0 })) : r();
			} else t.removeEventListener("click", i.current);
			r.current = !1;
		}, a = window.setTimeout(() => {
			t.addEventListener("pointerdown", e);
		}, 0);
		return () => {
			window.clearTimeout(a), t.removeEventListener("pointerdown", e), t.removeEventListener("click", i.current);
		};
	}, [t, n]), { onPointerDownCapture: () => r.current = !0 };
}
function Qn(e, t = globalThis?.document) {
	let n = Bn(e), r = I.useRef(!1);
	return I.useEffect(() => {
		let e = (e) => {
			e.target && !r.current && er(Gn, n, { originalEvent: e }, { discrete: !1 });
		};
		return t.addEventListener("focusin", e), () => t.removeEventListener("focusin", e);
	}, [t, n]), {
		onFocusCapture: () => r.current = !0,
		onBlurCapture: () => r.current = !1
	};
}
function $n() {
	let e = new CustomEvent(Un);
	document.dispatchEvent(e);
}
function er(e, t, n, { discrete: r }) {
	let i = n.originalEvent.target, a = new CustomEvent(e, {
		bubbles: !1,
		cancelable: !0,
		detail: n
	});
	t && i.addEventListener(e, t, { once: !0 }), r ? zn(i, a) : i.dispatchEvent(a);
}
//#endregion
//#region ../node_modules/@radix-ui/react-focus-guards/dist/index.mjs
var tr = 0;
function nr() {
	I.useEffect(() => {
		let e = document.querySelectorAll("[data-radix-focus-guard]");
		return document.body.insertAdjacentElement("afterbegin", e[0] ?? rr()), document.body.insertAdjacentElement("beforeend", e[1] ?? rr()), tr++, () => {
			tr === 1 && document.querySelectorAll("[data-radix-focus-guard]").forEach((e) => e.remove()), tr--;
		};
	}, []);
}
function rr() {
	let e = document.createElement("span");
	return e.setAttribute("data-radix-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
//#endregion
//#region ../node_modules/@radix-ui/react-focus-scope/dist/index.mjs
var ir = "focusScope.autoFocusOnMount", ar = "focusScope.autoFocusOnUnmount", or = {
	bubbles: !1,
	cancelable: !0
}, sr = "FocusScope", cr = I.forwardRef((e, t) => {
	let { loop: n = !1, trapped: r = !1, onMountAutoFocus: i, onUnmountAutoFocus: a, ...o } = e, [s, c] = I.useState(null), l = Bn(i), u = Bn(a), d = I.useRef(null), f = H(t, (e) => c(e)), p = I.useRef({
		paused: !1,
		pause() {
			this.paused = !0;
		},
		resume() {
			this.paused = !1;
		}
	}).current;
	I.useEffect(() => {
		if (r) {
			let e = function(e) {
				if (p.paused || !s) return;
				let t = e.target;
				s.contains(t) ? d.current = t : hr(d.current, { select: !0 });
			}, t = function(e) {
				if (p.paused || !s) return;
				let t = e.relatedTarget;
				t !== null && (s.contains(t) || hr(d.current, { select: !0 }));
			}, n = function(e) {
				if (document.activeElement === document.body) for (let t of e) t.removedNodes.length > 0 && hr(s);
			};
			document.addEventListener("focusin", e), document.addEventListener("focusout", t);
			let r = new MutationObserver(n);
			return s && r.observe(s, {
				childList: !0,
				subtree: !0
			}), () => {
				document.removeEventListener("focusin", e), document.removeEventListener("focusout", t), r.disconnect();
			};
		}
	}, [
		r,
		s,
		p.paused
	]), I.useEffect(() => {
		if (s) {
			gr.add(p);
			let e = document.activeElement;
			if (!s.contains(e)) {
				let t = new CustomEvent(ir, or);
				s.addEventListener(ir, l), s.dispatchEvent(t), t.defaultPrevented || (lr(yr(dr(s)), { select: !0 }), document.activeElement === e && hr(s));
			}
			return () => {
				s.removeEventListener(ir, l), setTimeout(() => {
					let t = new CustomEvent(ar, or);
					s.addEventListener(ar, u), s.dispatchEvent(t), t.defaultPrevented || hr(e ?? document.body, { select: !0 }), s.removeEventListener(ar, u), gr.remove(p);
				}, 0);
			};
		}
	}, [
		s,
		l,
		u,
		p
	]);
	let m = I.useCallback((e) => {
		if (!n && !r || p.paused) return;
		let t = e.key === "Tab" && !e.altKey && !e.ctrlKey && !e.metaKey, i = document.activeElement;
		if (t && i) {
			let t = e.currentTarget, [r, a] = ur(t);
			r && a ? !e.shiftKey && i === a ? (e.preventDefault(), n && hr(r, { select: !0 })) : e.shiftKey && i === r && (e.preventDefault(), n && hr(a, { select: !0 })) : i === t && e.preventDefault();
		}
	}, [
		n,
		r,
		p.paused
	]);
	return /* @__PURE__ */ (0, R.jsx)(U.div, {
		tabIndex: -1,
		...o,
		ref: f,
		onKeyDown: m
	});
});
cr.displayName = sr;
function lr(e, { select: t = !1 } = {}) {
	let n = document.activeElement;
	for (let r of e) if (hr(r, { select: t }), document.activeElement !== n) return;
}
function ur(e) {
	let t = dr(e);
	return [fr(t, e), fr(t.reverse(), e)];
}
function dr(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => {
		let t = e.tagName === "INPUT" && e.type === "hidden";
		return e.disabled || e.hidden || t ? NodeFilter.FILTER_SKIP : e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
	} });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
function fr(e, t) {
	for (let n of e) if (!pr(n, { upTo: t })) return n;
}
function pr(e, { upTo: t }) {
	if (getComputedStyle(e).visibility === "hidden") return !0;
	for (; e;) {
		if (t !== void 0 && e === t) return !1;
		if (getComputedStyle(e).display === "none") return !0;
		e = e.parentElement;
	}
	return !1;
}
function mr(e) {
	return e instanceof HTMLInputElement && "select" in e;
}
function hr(e, { select: t = !1 } = {}) {
	if (e && e.focus) {
		let n = document.activeElement;
		e.focus({ preventScroll: !0 }), e !== n && mr(e) && t && e.select();
	}
}
var gr = _r();
function _r() {
	let e = [];
	return {
		add(t) {
			let n = e[0];
			t !== n && n?.pause(), e = vr(e, t), e.unshift(t);
		},
		remove(t) {
			e = vr(e, t), e[0]?.resume();
		}
	};
}
function vr(e, t) {
	let n = [...e], r = n.indexOf(t);
	return r !== -1 && n.splice(r, 1), n;
}
function yr(e) {
	return e.filter((e) => e.tagName !== "A");
}
//#endregion
//#region ../node_modules/@radix-ui/react-use-layout-effect/dist/index.mjs
var br = globalThis?.document ? I.useLayoutEffect : () => {}, xr = I.useId || (() => void 0), Sr = 0;
function Cr(e) {
	let [t, n] = I.useState(xr());
	return br(() => {
		e || n((e) => e ?? String(Sr++));
	}, [e]), e || (t ? `radix-${t}` : "");
}
//#endregion
//#region ../node_modules/@floating-ui/utils/dist/floating-ui.utils.mjs
var wr = [
	"top",
	"right",
	"bottom",
	"left"
], Tr = Math.min, W = Math.max, Er = Math.round, Dr = Math.floor, G = (e) => ({
	x: e,
	y: e
}), Or = {
	left: "right",
	right: "left",
	bottom: "top",
	top: "bottom"
};
function kr(e, t, n) {
	return W(e, Tr(t, n));
}
function K(e, t) {
	return typeof e == "function" ? e(t) : e;
}
function q(e) {
	return e.split("-")[0];
}
function Ar(e) {
	return e.split("-")[1];
}
function jr(e) {
	return e === "x" ? "y" : "x";
}
function Mr(e) {
	return e === "y" ? "height" : "width";
}
function J(e) {
	let t = e[0];
	return t === "t" || t === "b" ? "y" : "x";
}
function Nr(e) {
	return jr(J(e));
}
function Pr(e, t, n) {
	n === void 0 && (n = !1);
	let r = Ar(e), i = Nr(e), a = Mr(i), o = i === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
	return t.reference[a] > t.floating[a] && (o = Ur(o)), [o, Ur(o)];
}
function Fr(e) {
	let t = Ur(e);
	return [
		Ir(e),
		t,
		Ir(t)
	];
}
function Ir(e) {
	return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
var Lr = ["left", "right"], Rr = ["right", "left"], zr = ["top", "bottom"], Br = ["bottom", "top"];
function Vr(e, t, n) {
	switch (e) {
		case "top":
		case "bottom": return n ? t ? Rr : Lr : t ? Lr : Rr;
		case "left":
		case "right": return t ? zr : Br;
		default: return [];
	}
}
function Hr(e, t, n, r) {
	let i = Ar(e), a = Vr(q(e), n === "start", r);
	return i && (a = a.map((e) => e + "-" + i), t && (a = a.concat(a.map(Ir)))), a;
}
function Ur(e) {
	let t = q(e);
	return Or[t] + e.slice(t.length);
}
function Wr(e) {
	return {
		top: 0,
		right: 0,
		bottom: 0,
		left: 0,
		...e
	};
}
function Gr(e) {
	return typeof e == "number" ? {
		top: e,
		right: e,
		bottom: e,
		left: e
	} : Wr(e);
}
function Kr(e) {
	let { x: t, y: n, width: r, height: i } = e;
	return {
		width: r,
		height: i,
		top: n,
		left: t,
		right: t + r,
		bottom: n + i,
		x: t,
		y: n
	};
}
//#endregion
//#region ../node_modules/@floating-ui/core/dist/floating-ui.core.mjs
function qr(e, t, n) {
	let { reference: r, floating: i } = e, a = J(t), o = Nr(t), s = Mr(o), c = q(t), l = a === "y", u = r.x + r.width / 2 - i.width / 2, d = r.y + r.height / 2 - i.height / 2, f = r[s] / 2 - i[s] / 2, p;
	switch (c) {
		case "top":
			p = {
				x: u,
				y: r.y - i.height
			};
			break;
		case "bottom":
			p = {
				x: u,
				y: r.y + r.height
			};
			break;
		case "right":
			p = {
				x: r.x + r.width,
				y: d
			};
			break;
		case "left":
			p = {
				x: r.x - i.width,
				y: d
			};
			break;
		default: p = {
			x: r.x,
			y: r.y
		};
	}
	switch (Ar(t)) {
		case "start":
			p[o] -= f * (n && l ? -1 : 1);
			break;
		case "end": p[o] += f * (n && l ? -1 : 1);
	}
	return p;
}
async function Jr(e, t) {
	t === void 0 && (t = {});
	let { x: n, y: r, platform: i, rects: a, elements: o, strategy: s } = e, { boundary: c = "clippingAncestors", rootBoundary: l = "viewport", elementContext: u = "floating", altBoundary: d = !1, padding: f = 0 } = K(t, e), p = Gr(f), m = o[d ? u === "floating" ? "reference" : "floating" : u], h = Kr(await i.getClippingRect({
		element: await (i.isElement == null ? void 0 : i.isElement(m)) ?? !0 ? m : m.contextElement || await (i.getDocumentElement == null ? void 0 : i.getDocumentElement(o.floating)),
		boundary: c,
		rootBoundary: l,
		strategy: s
	})), g = u === "floating" ? {
		x: n,
		y: r,
		width: a.floating.width,
		height: a.floating.height
	} : a.reference, _ = await (i.getOffsetParent == null ? void 0 : i.getOffsetParent(o.floating)), v = await (i.isElement == null ? void 0 : i.isElement(_)) && await (i.getScale == null ? void 0 : i.getScale(_)) || {
		x: 1,
		y: 1
	}, y = Kr(i.convertOffsetParentRelativeRectToViewportRelativeRect ? await i.convertOffsetParentRelativeRectToViewportRelativeRect({
		elements: o,
		rect: g,
		offsetParent: _,
		strategy: s
	}) : g);
	return {
		top: (h.top - y.top + p.top) / v.y,
		bottom: (y.bottom - h.bottom + p.bottom) / v.y,
		left: (h.left - y.left + p.left) / v.x,
		right: (y.right - h.right + p.right) / v.x
	};
}
var Yr = 50, Xr = async (e, t, n) => {
	let { placement: r = "bottom", strategy: i = "absolute", middleware: a = [], platform: o } = n, s = o.detectOverflow ? o : {
		...o,
		detectOverflow: Jr
	}, c = await (o.isRTL == null ? void 0 : o.isRTL(t)), l = await o.getElementRects({
		reference: e,
		floating: t,
		strategy: i
	}), { x: u, y: d } = qr(l, r, c), f = r, p = 0, m = {};
	for (let n = 0; n < a.length; n++) {
		let h = a[n];
		if (!h) continue;
		let { name: g, fn: _ } = h, { x: v, y, data: b, reset: x } = await _({
			x: u,
			y: d,
			initialPlacement: r,
			placement: f,
			strategy: i,
			middlewareData: m,
			rects: l,
			platform: s,
			elements: {
				reference: e,
				floating: t
			}
		});
		u = v ?? u, d = y ?? d, m[g] = {
			...m[g],
			...b
		}, x && p < Yr && (p++, typeof x == "object" && (x.placement && (f = x.placement), x.rects && (l = x.rects === !0 ? await o.getElementRects({
			reference: e,
			floating: t,
			strategy: i
		}) : x.rects), {x: u, y: d} = qr(l, f, c)), n = -1);
	}
	return {
		x: u,
		y: d,
		placement: f,
		strategy: i,
		middlewareData: m
	};
}, Zr = (e) => ({
	name: "arrow",
	options: e,
	async fn(t) {
		let { x: n, y: r, placement: i, rects: a, platform: o, elements: s, middlewareData: c } = t, { element: l, padding: u = 0 } = K(e, t) || {};
		if (l == null) return {};
		let d = Gr(u), f = {
			x: n,
			y: r
		}, p = Nr(i), m = Mr(p), h = await o.getDimensions(l), g = p === "y", _ = g ? "top" : "left", v = g ? "bottom" : "right", y = g ? "clientHeight" : "clientWidth", b = a.reference[m] + a.reference[p] - f[p] - a.floating[m], x = f[p] - a.reference[p], S = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(l)), C = S ? S[y] : 0;
		(!C || !await (o.isElement == null ? void 0 : o.isElement(S))) && (C = s.floating[y] || a.floating[m]);
		let w = b / 2 - x / 2, T = C / 2 - h[m] / 2 - 1, E = Tr(d[_], T), D = Tr(d[v], T), ee = E, O = C - h[m] - D, k = C / 2 - h[m] / 2 + w, te = kr(ee, k, O), A = !c.arrow && Ar(i) != null && k !== te && a.reference[m] / 2 - (k < ee ? E : D) - h[m] / 2 < 0, j = A ? k < ee ? k - ee : k - O : 0;
		return {
			[p]: f[p] + j,
			data: {
				[p]: te,
				centerOffset: k - te - j,
				...A && { alignmentOffset: j }
			},
			reset: A
		};
	}
}), Qr = function(e) {
	return e === void 0 && (e = {}), {
		name: "flip",
		options: e,
		async fn(t) {
			var n;
			let { placement: r, middlewareData: i, rects: a, initialPlacement: o, platform: s, elements: c } = t, { mainAxis: l = !0, crossAxis: u = !0, fallbackPlacements: d, fallbackStrategy: f = "bestFit", fallbackAxisSideDirection: p = "none", flipAlignment: m = !0, ...h } = K(e, t);
			if ((n = i.arrow) != null && n.alignmentOffset) return {};
			let g = q(r), _ = J(o), v = q(o) === o, y = await (s.isRTL == null ? void 0 : s.isRTL(c.floating)), b = d || (v || !m ? [Ur(o)] : Fr(o)), x = p !== "none";
			!d && x && b.push(...Hr(o, m, p, y));
			let S = [o, ...b], C = await s.detectOverflow(t, h), w = [], T = i.flip?.overflows || [];
			if (l && w.push(C[g]), u) {
				let e = Pr(r, a, y);
				w.push(C[e[0]], C[e[1]]);
			}
			if (T = [...T, {
				placement: r,
				overflows: w
			}], !w.every((e) => e <= 0)) {
				let e = (i.flip?.index || 0) + 1, t = S[e];
				if (t && (u !== "alignment" || _ === J(t) || T.every((e) => J(e.placement) !== _ || e.overflows[0] > 0))) return {
					data: {
						index: e,
						overflows: T
					},
					reset: { placement: t }
				};
				let n = T.filter((e) => e.overflows[0] <= 0).sort((e, t) => e.overflows[1] - t.overflows[1])[0]?.placement;
				if (!n) switch (f) {
					case "bestFit": {
						let e = T.filter((e) => {
							if (x) {
								let t = J(e.placement);
								return t === _ || t === "y";
							}
							return !0;
						}).map((e) => [e.placement, e.overflows.filter((e) => e > 0).reduce((e, t) => e + t, 0)]).sort((e, t) => e[1] - t[1])[0]?.[0];
						e && (n = e);
						break;
					}
					case "initialPlacement": n = o;
				}
				if (r !== n) return { reset: { placement: n } };
			}
			return {};
		}
	};
};
function $r(e, t) {
	return {
		top: e.top - t.height,
		right: e.right - t.width,
		bottom: e.bottom - t.height,
		left: e.left - t.width
	};
}
function ei(e) {
	return wr.some((t) => e[t] >= 0);
}
var ti = function(e) {
	return e === void 0 && (e = {}), {
		name: "hide",
		options: e,
		async fn(t) {
			let { rects: n, platform: r } = t, { strategy: i = "referenceHidden", ...a } = K(e, t);
			switch (i) {
				case "referenceHidden": {
					let e = $r(await r.detectOverflow(t, {
						...a,
						elementContext: "reference"
					}), n.reference);
					return { data: {
						referenceHiddenOffsets: e,
						referenceHidden: ei(e)
					} };
				}
				case "escaped": {
					let e = $r(await r.detectOverflow(t, {
						...a,
						altBoundary: !0
					}), n.floating);
					return { data: {
						escapedOffsets: e,
						escaped: ei(e)
					} };
				}
				default: return {};
			}
		}
	};
}, ni = /*#__PURE__*/ new Set(["left", "top"]);
async function ri(e, t) {
	let { placement: n, platform: r, elements: i } = e, a = await (r.isRTL == null ? void 0 : r.isRTL(i.floating)), o = q(n), s = Ar(n), c = J(n) === "y", l = ni.has(o) ? -1 : 1, u = a && c ? -1 : 1, d = K(t, e), { mainAxis: f, crossAxis: p, alignmentAxis: m } = typeof d == "number" ? {
		mainAxis: d,
		crossAxis: 0,
		alignmentAxis: null
	} : {
		mainAxis: d.mainAxis || 0,
		crossAxis: d.crossAxis || 0,
		alignmentAxis: d.alignmentAxis
	};
	return s && typeof m == "number" && (p = s === "end" ? m * -1 : m), c ? {
		x: p * u,
		y: f * l
	} : {
		x: f * l,
		y: p * u
	};
}
var ii = function(e) {
	return e === void 0 && (e = 0), {
		name: "offset",
		options: e,
		async fn(t) {
			var n;
			let { x: r, y: i, placement: a, middlewareData: o } = t, s = await ri(t, e);
			return a === o.offset?.placement && (n = o.arrow) != null && n.alignmentOffset ? {} : {
				x: r + s.x,
				y: i + s.y,
				data: {
					...s,
					placement: a
				}
			};
		}
	};
}, ai = function(e) {
	return e === void 0 && (e = {}), {
		name: "shift",
		options: e,
		async fn(t) {
			let { x: n, y: r, placement: i, platform: a } = t, { mainAxis: o = !0, crossAxis: s = !1, limiter: c = { fn: (e) => {
				let { x: t, y: n } = e;
				return {
					x: t,
					y: n
				};
			} }, ...l } = K(e, t), u = {
				x: n,
				y: r
			}, d = await a.detectOverflow(t, l), f = J(q(i)), p = jr(f), m = u[p], h = u[f];
			if (o) {
				let e = p === "y" ? "top" : "left", t = p === "y" ? "bottom" : "right", n = m + d[e], r = m - d[t];
				m = kr(n, m, r);
			}
			if (s) {
				let e = f === "y" ? "top" : "left", t = f === "y" ? "bottom" : "right", n = h + d[e], r = h - d[t];
				h = kr(n, h, r);
			}
			let g = c.fn({
				...t,
				[p]: m,
				[f]: h
			});
			return {
				...g,
				data: {
					x: g.x - n,
					y: g.y - r,
					enabled: {
						[p]: o,
						[f]: s
					}
				}
			};
		}
	};
}, oi = function(e) {
	return e === void 0 && (e = {}), {
		options: e,
		fn(t) {
			let { x: n, y: r, placement: i, rects: a, middlewareData: o } = t, { offset: s = 0, mainAxis: c = !0, crossAxis: l = !0 } = K(e, t), u = {
				x: n,
				y: r
			}, d = J(i), f = jr(d), p = u[f], m = u[d], h = K(s, t), g = typeof h == "number" ? {
				mainAxis: h,
				crossAxis: 0
			} : {
				mainAxis: 0,
				crossAxis: 0,
				...h
			};
			if (c) {
				let e = f === "y" ? "height" : "width", t = a.reference[f] - a.floating[e] + g.mainAxis, n = a.reference[f] + a.reference[e] - g.mainAxis;
				p < t ? p = t : p > n && (p = n);
			}
			if (l) {
				let e = f === "y" ? "width" : "height", t = ni.has(q(i)), n = a.reference[d] - a.floating[e] + (t && o.offset?.[d] || 0) + (t ? 0 : g.crossAxis), r = a.reference[d] + a.reference[e] + (t ? 0 : o.offset?.[d] || 0) - (t ? g.crossAxis : 0);
				m < n ? m = n : m > r && (m = r);
			}
			return {
				[f]: p,
				[d]: m
			};
		}
	};
}, si = function(e) {
	return e === void 0 && (e = {}), {
		name: "size",
		options: e,
		async fn(t) {
			var n, r;
			let { placement: i, rects: a, platform: o, elements: s } = t, { apply: c = () => {}, ...l } = K(e, t), u = await o.detectOverflow(t, l), d = q(i), f = Ar(i), p = J(i) === "y", { width: m, height: h } = a.floating, g, _;
			d === "top" || d === "bottom" ? (g = d, _ = f === (await (o.isRTL == null ? void 0 : o.isRTL(s.floating)) ? "start" : "end") ? "left" : "right") : (_ = d, g = f === "end" ? "top" : "bottom");
			let v = h - u.top - u.bottom, y = m - u.left - u.right, b = Tr(h - u[g], v), x = Tr(m - u[_], y), S = !t.middlewareData.shift, C = b, w = x;
			if ((n = t.middlewareData.shift) != null && n.enabled.x && (w = y), (r = t.middlewareData.shift) != null && r.enabled.y && (C = v), S && !f) {
				let e = W(u.left, 0), t = W(u.right, 0), n = W(u.top, 0), r = W(u.bottom, 0);
				p ? w = m - 2 * (e !== 0 || t !== 0 ? e + t : W(u.left, u.right)) : C = h - 2 * (n !== 0 || r !== 0 ? n + r : W(u.top, u.bottom));
			}
			await c({
				...t,
				availableWidth: w,
				availableHeight: C
			});
			let T = await o.getDimensions(s.floating);
			return m !== T.width || h !== T.height ? { reset: { rects: !0 } } : {};
		}
	};
};
//#endregion
//#region ../node_modules/@floating-ui/utils/dist/floating-ui.utils.dom.mjs
function ci() {
	return typeof window < "u";
}
function li(e) {
	return ui(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function Y(e) {
	var t;
	return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function X(e) {
	return ((ui(e) ? e.ownerDocument : e.document) || window.document)?.documentElement;
}
function ui(e) {
	return ci() ? e instanceof Node || e instanceof Y(e).Node : !1;
}
function Z(e) {
	return ci() ? e instanceof Element || e instanceof Y(e).Element : !1;
}
function di(e) {
	return ci() ? e instanceof HTMLElement || e instanceof Y(e).HTMLElement : !1;
}
function fi(e) {
	return !ci() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof Y(e).ShadowRoot;
}
function pi(e) {
	let { overflow: t, overflowX: n, overflowY: r, display: i } = Q(e);
	return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && i !== "inline" && i !== "contents";
}
function mi(e) {
	return /^(table|td|th)$/.test(li(e));
}
function hi(e) {
	try {
		if (e.matches(":popover-open")) return !0;
	} catch {}
	try {
		return e.matches(":modal");
	} catch {
		return !1;
	}
}
var gi = /transform|translate|scale|rotate|perspective|filter/, _i = /paint|layout|strict|content/, vi = (e) => !!e && e !== "none", yi;
function bi(e) {
	let t = Z(e) ? Q(e) : e;
	return vi(t.transform) || vi(t.translate) || vi(t.scale) || vi(t.rotate) || vi(t.perspective) || !Si() && (vi(t.backdropFilter) || vi(t.filter)) || gi.test(t.willChange || "") || _i.test(t.contain || "");
}
function xi(e) {
	let t = Ti(e);
	for (; di(t) && !Ci(t);) {
		if (bi(t)) return t;
		if (hi(t)) return null;
		t = Ti(t);
	}
	return null;
}
function Si() {
	return yi ??= typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none"), yi;
}
function Ci(e) {
	return /^(html|body|#document)$/.test(li(e));
}
function Q(e) {
	return Y(e).getComputedStyle(e);
}
function wi(e) {
	return Z(e) ? {
		scrollLeft: e.scrollLeft,
		scrollTop: e.scrollTop
	} : {
		scrollLeft: e.scrollX,
		scrollTop: e.scrollY
	};
}
function Ti(e) {
	if (li(e) === "html") return e;
	let t = e.assignedSlot || e.parentNode || fi(e) && e.host || X(e);
	return fi(t) ? t.host : t;
}
function Ei(e) {
	let t = Ti(e);
	return Ci(t) ? e.ownerDocument ? e.ownerDocument.body : e.body : di(t) && pi(t) ? t : Ei(t);
}
function Di(e, t, n) {
	t === void 0 && (t = []), n === void 0 && (n = !0);
	let r = Ei(e), i = r === e.ownerDocument?.body, a = Y(r);
	if (i) {
		let e = Oi(a);
		return t.concat(a, a.visualViewport || [], pi(r) ? r : [], e && n ? Di(e) : []);
	}
	return t.concat(r, Di(r, [], n));
}
function Oi(e) {
	return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
//#endregion
//#region ../node_modules/@floating-ui/dom/dist/floating-ui.dom.mjs
function ki(e) {
	let t = Q(e), n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0, i = di(e), a = i ? e.offsetWidth : n, o = i ? e.offsetHeight : r, s = Er(n) !== a || Er(r) !== o;
	return s && (n = a, r = o), {
		width: n,
		height: r,
		$: s
	};
}
function Ai(e) {
	return Z(e) ? e : e.contextElement;
}
function ji(e) {
	let t = Ai(e);
	if (!di(t)) return G(1);
	let n = t.getBoundingClientRect(), { width: r, height: i, $: a } = ki(t), o = (a ? Er(n.width) : n.width) / r, s = (a ? Er(n.height) : n.height) / i;
	return (!o || !Number.isFinite(o)) && (o = 1), (!s || !Number.isFinite(s)) && (s = 1), {
		x: o,
		y: s
	};
}
var Mi = /*#__PURE__*/ G(0);
function Ni(e) {
	let t = Y(e);
	return !Si() || !t.visualViewport ? Mi : {
		x: t.visualViewport.offsetLeft,
		y: t.visualViewport.offsetTop
	};
}
function Pi(e, t, n) {
	return t === void 0 && (t = !1), !n || t && n !== Y(e) ? !1 : t;
}
function Fi(e, t, n, r) {
	t === void 0 && (t = !1), n === void 0 && (n = !1);
	let i = e.getBoundingClientRect(), a = Ai(e), o = G(1);
	t && (r ? Z(r) && (o = ji(r)) : o = ji(e));
	let s = Pi(a, n, r) ? Ni(a) : G(0), c = (i.left + s.x) / o.x, l = (i.top + s.y) / o.y, u = i.width / o.x, d = i.height / o.y;
	if (a) {
		let e = Y(a), t = r && Z(r) ? Y(r) : r, n = e, i = Oi(n);
		for (; i && r && t !== n;) {
			let e = ji(i), t = i.getBoundingClientRect(), r = Q(i), a = t.left + (i.clientLeft + parseFloat(r.paddingLeft)) * e.x, o = t.top + (i.clientTop + parseFloat(r.paddingTop)) * e.y;
			c *= e.x, l *= e.y, u *= e.x, d *= e.y, c += a, l += o, n = Y(i), i = Oi(n);
		}
	}
	return Kr({
		width: u,
		height: d,
		x: c,
		y: l
	});
}
function Ii(e, t) {
	let n = wi(e).scrollLeft;
	return t ? t.left + n : Fi(X(e)).left + n;
}
function Li(e, t) {
	let n = e.getBoundingClientRect();
	return {
		x: n.left + t.scrollLeft - Ii(e, n),
		y: n.top + t.scrollTop
	};
}
function Ri(e) {
	let { elements: t, rect: n, offsetParent: r, strategy: i } = e, a = i === "fixed", o = X(r), s = t ? hi(t.floating) : !1;
	if (r === o || s && a) return n;
	let c = {
		scrollLeft: 0,
		scrollTop: 0
	}, l = G(1), u = G(0), d = di(r);
	if ((d || !d && !a) && ((li(r) !== "body" || pi(o)) && (c = wi(r)), d)) {
		let e = Fi(r);
		l = ji(r), u.x = e.x + r.clientLeft, u.y = e.y + r.clientTop;
	}
	let f = o && !d && !a ? Li(o, c) : G(0);
	return {
		width: n.width * l.x,
		height: n.height * l.y,
		x: n.x * l.x - c.scrollLeft * l.x + u.x + f.x,
		y: n.y * l.y - c.scrollTop * l.y + u.y + f.y
	};
}
function zi(e) {
	return Array.from(e.getClientRects());
}
function Bi(e) {
	let t = X(e), n = wi(e), r = e.ownerDocument.body, i = W(t.scrollWidth, t.clientWidth, r.scrollWidth, r.clientWidth), a = W(t.scrollHeight, t.clientHeight, r.scrollHeight, r.clientHeight), o = -n.scrollLeft + Ii(e), s = -n.scrollTop;
	return Q(r).direction === "rtl" && (o += W(t.clientWidth, r.clientWidth) - i), {
		width: i,
		height: a,
		x: o,
		y: s
	};
}
var Vi = 25;
function Hi(e, t) {
	let n = Y(e), r = X(e), i = n.visualViewport, a = r.clientWidth, o = r.clientHeight, s = 0, c = 0;
	if (i) {
		a = i.width, o = i.height;
		let e = Si();
		(!e || e && t === "fixed") && (s = i.offsetLeft, c = i.offsetTop);
	}
	let l = Ii(r);
	if (l <= 0) {
		let e = r.ownerDocument, t = e.body, n = getComputedStyle(t), i = e.compatMode === "CSS1Compat" && parseFloat(n.marginLeft) + parseFloat(n.marginRight) || 0, o = Math.abs(r.clientWidth - t.clientWidth - i);
		o <= Vi && (a -= o);
	} else l <= Vi && (a += l);
	return {
		width: a,
		height: o,
		x: s,
		y: c
	};
}
function Ui(e, t) {
	let n = Fi(e, !0, t === "fixed"), r = n.top + e.clientTop, i = n.left + e.clientLeft, a = di(e) ? ji(e) : G(1);
	return {
		width: e.clientWidth * a.x,
		height: e.clientHeight * a.y,
		x: i * a.x,
		y: r * a.y
	};
}
function Wi(e, t, n) {
	let r;
	if (t === "viewport") r = Hi(e, n);
	else if (t === "document") r = Bi(X(e));
	else if (Z(t)) r = Ui(t, n);
	else {
		let n = Ni(e);
		r = {
			x: t.x - n.x,
			y: t.y - n.y,
			width: t.width,
			height: t.height
		};
	}
	return Kr(r);
}
function Gi(e, t) {
	let n = Ti(e);
	return n === t || !Z(n) || Ci(n) ? !1 : Q(n).position === "fixed" || Gi(n, t);
}
function Ki(e, t) {
	let n = t.get(e);
	if (n) return n;
	let r = Di(e, [], !1).filter((e) => Z(e) && li(e) !== "body"), i = null, a = Q(e).position === "fixed", o = a ? Ti(e) : e;
	for (; Z(o) && !Ci(o);) {
		let t = Q(o), n = bi(o);
		!n && t.position === "fixed" && (i = null), (a ? !n && !i : !n && t.position === "static" && i && (i.position === "absolute" || i.position === "fixed") || pi(o) && !n && Gi(e, o)) ? r = r.filter((e) => e !== o) : i = t, o = Ti(o);
	}
	return t.set(e, r), r;
}
function qi(e) {
	let { element: t, boundary: n, rootBoundary: r, strategy: i } = e, a = [...n === "clippingAncestors" ? hi(t) ? [] : Ki(t, this._c) : [].concat(n), r], o = Wi(t, a[0], i), s = o.top, c = o.right, l = o.bottom, u = o.left;
	for (let e = 1; e < a.length; e++) {
		let n = Wi(t, a[e], i);
		s = W(n.top, s), c = Tr(n.right, c), l = Tr(n.bottom, l), u = W(n.left, u);
	}
	return {
		width: c - u,
		height: l - s,
		x: u,
		y: s
	};
}
function Ji(e) {
	let { width: t, height: n } = ki(e);
	return {
		width: t,
		height: n
	};
}
function Yi(e, t, n) {
	let r = di(t), i = X(t), a = n === "fixed", o = Fi(e, !0, a, t), s = {
		scrollLeft: 0,
		scrollTop: 0
	}, c = G(0);
	function l() {
		c.x = Ii(i);
	}
	if (r || !r && !a) {
		if ((li(t) !== "body" || pi(i)) && (s = wi(t)), r) {
			let e = Fi(t, !0, a, t);
			c.x = e.x + t.clientLeft, c.y = e.y + t.clientTop;
		} else i && l();
	}
	a && !r && i && l();
	let u = i && !r && !a ? Li(i, s) : G(0);
	return {
		x: o.left + s.scrollLeft - c.x - u.x,
		y: o.top + s.scrollTop - c.y - u.y,
		width: o.width,
		height: o.height
	};
}
function Xi(e) {
	return Q(e).position === "static";
}
function Zi(e, t) {
	if (!di(e) || Q(e).position === "fixed") return null;
	if (t) return t(e);
	let n = e.offsetParent;
	return X(e) === n && (n = n.ownerDocument.body), n;
}
function Qi(e, t) {
	let n = Y(e);
	if (hi(e)) return n;
	if (!di(e)) {
		let t = Ti(e);
		for (; t && !Ci(t);) {
			if (Z(t) && !Xi(t)) return t;
			t = Ti(t);
		}
		return n;
	}
	let r = Zi(e, t);
	for (; r && mi(r) && Xi(r);) r = Zi(r, t);
	return r && Ci(r) && Xi(r) && !bi(r) ? n : r || xi(e) || n;
}
var $i = async function(e) {
	let t = this.getOffsetParent || Qi, n = this.getDimensions, r = await n(e.floating);
	return {
		reference: Yi(e.reference, await t(e.floating), e.strategy),
		floating: {
			x: 0,
			y: 0,
			width: r.width,
			height: r.height
		}
	};
};
function ea(e) {
	return Q(e).direction === "rtl";
}
var ta = {
	convertOffsetParentRelativeRectToViewportRelativeRect: Ri,
	getDocumentElement: X,
	getClippingRect: qi,
	getOffsetParent: Qi,
	getElementRects: $i,
	getClientRects: zi,
	getDimensions: Ji,
	getScale: ji,
	isElement: Z,
	isRTL: ea
};
function na(e, t) {
	return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function ra(e, t) {
	let n = null, r, i = X(e);
	function a() {
		var e;
		clearTimeout(r), (e = n) == null || e.disconnect(), n = null;
	}
	function o(s, c) {
		s === void 0 && (s = !1), c === void 0 && (c = 1), a();
		let l = e.getBoundingClientRect(), { left: u, top: d, width: f, height: p } = l;
		if (s || t(), !f || !p) return;
		let m = Dr(d), h = Dr(i.clientWidth - (u + f)), g = Dr(i.clientHeight - (d + p)), _ = Dr(u), v = {
			rootMargin: -m + "px " + -h + "px " + -g + "px " + -_ + "px",
			threshold: W(0, Tr(1, c)) || 1
		}, y = !0;
		function b(t) {
			let n = t[0].intersectionRatio;
			if (n !== c) {
				if (!y) return o();
				n ? o(!1, n) : r = setTimeout(() => {
					o(!1, 1e-7);
				}, 1e3);
			}
			n === 1 && !na(l, e.getBoundingClientRect()) && o(), y = !1;
		}
		try {
			n = new IntersectionObserver(b, {
				...v,
				root: i.ownerDocument
			});
		} catch {
			n = new IntersectionObserver(b, v);
		}
		n.observe(e);
	}
	return o(!0), a;
}
function ia(e, t, n, r) {
	r === void 0 && (r = {});
	let { ancestorScroll: i = !0, ancestorResize: a = !0, elementResize: o = typeof ResizeObserver == "function", layoutShift: s = typeof IntersectionObserver == "function", animationFrame: c = !1 } = r, l = Ai(e), u = i || a ? [...l ? Di(l) : [], ...t ? Di(t) : []] : [];
	u.forEach((e) => {
		i && e.addEventListener("scroll", n, { passive: !0 }), a && e.addEventListener("resize", n);
	});
	let d = l && s ? ra(l, n) : null, f = -1, p = null;
	o && (p = new ResizeObserver((e) => {
		let [r] = e;
		r && r.target === l && p && t && (p.unobserve(t), cancelAnimationFrame(f), f = requestAnimationFrame(() => {
			var e;
			(e = p) == null || e.observe(t);
		})), n();
	}), l && !c && p.observe(l), t && p.observe(t));
	let m, h = c ? Fi(e) : null;
	c && g();
	function g() {
		let t = Fi(e);
		h && !na(h, t) && n(), h = t, m = requestAnimationFrame(g);
	}
	return n(), () => {
		var e;
		u.forEach((e) => {
			i && e.removeEventListener("scroll", n), a && e.removeEventListener("resize", n);
		}), d?.(), (e = p) == null || e.disconnect(), p = null, c && cancelAnimationFrame(m);
	};
}
var aa = ii, oa = ai, sa = Qr, ca = si, la = ti, ua = Zr, da = oi, fa = (e, t, n) => {
	let r = /* @__PURE__ */ new Map(), i = {
		platform: ta,
		...n
	}, a = {
		...i.platform,
		_c: r
	};
	return Xr(e, t, {
		...i,
		platform: a
	});
}, pa = typeof document < "u" ? I.useLayoutEffect : function() {};
function ma(e, t) {
	if (e === t) return !0;
	if (typeof e != typeof t) return !1;
	if (typeof e == "function" && e.toString() === t.toString()) return !0;
	let n, r, i;
	if (e && t && typeof e == "object") {
		if (Array.isArray(e)) {
			if (n = e.length, n !== t.length) return !1;
			for (r = n; r-- !== 0;) if (!ma(e[r], t[r])) return !1;
			return !0;
		}
		if (i = Object.keys(e), n = i.length, n !== Object.keys(t).length) return !1;
		for (r = n; r-- !== 0;) if (!{}.hasOwnProperty.call(t, i[r])) return !1;
		for (r = n; r-- !== 0;) {
			let n = i[r];
			if (!(n === "_owner" && e.$$typeof) && !ma(e[n], t[n])) return !1;
		}
		return !0;
	}
	return e !== e && t !== t;
}
function ha(e) {
	return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function ga(e, t) {
	let n = ha(e);
	return Math.round(t * n) / n;
}
function _a(e) {
	let t = I.useRef(e);
	return pa(() => {
		t.current = e;
	}), t;
}
function va(e) {
	e === void 0 && (e = {});
	let { placement: t = "bottom", strategy: n = "absolute", middleware: r = [], platform: i, elements: { reference: a, floating: o } = {}, transform: s = !0, whileElementsMounted: c, open: l } = e, [u, d] = I.useState({
		x: 0,
		y: 0,
		strategy: n,
		placement: t,
		middlewareData: {},
		isPositioned: !1
	}), [f, p] = I.useState(r);
	ma(f, r) || p(r);
	let [m, h] = I.useState(null), [g, _] = I.useState(null), v = I.useCallback((e) => {
		e !== S.current && (S.current = e, h(e));
	}, []), y = I.useCallback((e) => {
		e !== C.current && (C.current = e, _(e));
	}, []), b = a || m, x = o || g, S = I.useRef(null), C = I.useRef(null), w = I.useRef(u), T = c != null, E = _a(c), D = _a(i), ee = _a(l), O = I.useCallback(() => {
		if (!S.current || !C.current) return;
		let e = {
			placement: t,
			strategy: n,
			middleware: f
		};
		D.current && (e.platform = D.current), fa(S.current, C.current, e).then((e) => {
			let t = {
				...e,
				isPositioned: ee.current !== !1
			};
			k.current && !ma(w.current, t) && (w.current = t, Tt.flushSync(() => {
				d(t);
			}));
		});
	}, [
		f,
		t,
		n,
		D,
		ee
	]);
	pa(() => {
		l === !1 && w.current.isPositioned && (w.current.isPositioned = !1, d((e) => ({
			...e,
			isPositioned: !1
		})));
	}, [l]);
	let k = I.useRef(!1);
	pa(() => (k.current = !0, () => {
		k.current = !1;
	}), []), pa(() => {
		if (b && (S.current = b), x && (C.current = x), b && x) {
			if (E.current) return E.current(b, x, O);
			O();
		}
	}, [
		b,
		x,
		O,
		E,
		T
	]);
	let te = I.useMemo(() => ({
		reference: S,
		floating: C,
		setReference: v,
		setFloating: y
	}), [v, y]), A = I.useMemo(() => ({
		reference: b,
		floating: x
	}), [b, x]), j = I.useMemo(() => {
		let e = {
			position: n,
			left: 0,
			top: 0
		};
		if (!A.floating) return e;
		let t = ga(A.floating, u.x), r = ga(A.floating, u.y);
		return s ? {
			...e,
			transform: "translate(" + t + "px, " + r + "px)",
			...ha(A.floating) >= 1.5 && { willChange: "transform" }
		} : {
			position: n,
			left: t,
			top: r
		};
	}, [
		n,
		s,
		A.floating,
		u.x,
		u.y
	]);
	return I.useMemo(() => ({
		...u,
		update: O,
		refs: te,
		elements: A,
		floatingStyles: j
	}), [
		u,
		O,
		te,
		A,
		j
	]);
}
var ya = (e) => {
	function t(e) {
		return {}.hasOwnProperty.call(e, "current");
	}
	return {
		name: "arrow",
		options: e,
		fn(n) {
			let { element: r, padding: i } = typeof e == "function" ? e(n) : e;
			return r && t(r) ? r.current == null ? {} : ua({
				element: r.current,
				padding: i
			}).fn(n) : r ? ua({
				element: r,
				padding: i
			}).fn(n) : {};
		}
	};
}, ba = (e, t) => {
	let n = aa(e);
	return {
		name: n.name,
		fn: n.fn,
		options: [e, t]
	};
}, xa = (e, t) => {
	let n = oa(e);
	return {
		name: n.name,
		fn: n.fn,
		options: [e, t]
	};
}, Sa = (e, t) => ({
	fn: da(e).fn,
	options: [e, t]
}), Ca = (e, t) => {
	let n = sa(e);
	return {
		name: n.name,
		fn: n.fn,
		options: [e, t]
	};
}, wa = (e, t) => {
	let n = ca(e);
	return {
		name: n.name,
		fn: n.fn,
		options: [e, t]
	};
}, Ta = (e, t) => {
	let n = la(e);
	return {
		name: n.name,
		fn: n.fn,
		options: [e, t]
	};
}, Ea = (e, t) => {
	let n = ya(e);
	return {
		name: n.name,
		fn: n.fn,
		options: [e, t]
	};
}, Da = "Arrow", Oa = I.forwardRef((e, t) => {
	let { children: n, width: r = 10, height: i = 5, ...a } = e;
	return /* @__PURE__ */ (0, R.jsx)(U.svg, {
		...a,
		ref: t,
		width: r,
		height: i,
		viewBox: "0 0 30 10",
		preserveAspectRatio: "none",
		children: e.asChild ? n : /* @__PURE__ */ (0, R.jsx)("polygon", { points: "0,0 30,0 15,10" })
	});
});
Oa.displayName = Da;
var ka = Oa;
//#endregion
//#region ../node_modules/@radix-ui/react-use-size/dist/index.mjs
function Aa(e) {
	let [t, n] = I.useState(void 0);
	return br(() => {
		if (e) {
			n({
				width: e.offsetWidth,
				height: e.offsetHeight
			});
			let t = new ResizeObserver((t) => {
				if (!Array.isArray(t) || !t.length) return;
				let r = t[0], i, a;
				if ("borderBoxSize" in r) {
					let e = r.borderBoxSize, t = Array.isArray(e) ? e[0] : e;
					i = t.inlineSize, a = t.blockSize;
				} else i = e.offsetWidth, a = e.offsetHeight;
				n({
					width: i,
					height: a
				});
			});
			return t.observe(e, { box: "border-box" }), () => t.unobserve(e);
		}
		n(void 0);
	}, [e]), t;
}
//#endregion
//#region ../node_modules/@radix-ui/react-popper/dist/index.mjs
var ja = "Popper", [Ma, Na] = jn(ja), [Pa, Fa] = Ma(ja), Ia = (e) => {
	let { __scopePopper: t, children: n } = e, [r, i] = I.useState(null);
	return /* @__PURE__ */ (0, R.jsx)(Pa, {
		scope: t,
		anchor: r,
		onAnchorChange: i,
		children: n
	});
};
Ia.displayName = ja;
var La = "PopperAnchor", Ra = I.forwardRef((e, t) => {
	let { __scopePopper: n, virtualRef: r, ...i } = e, a = Fa(La, n), o = I.useRef(null), s = H(t, o), c = I.useRef(null);
	return I.useEffect(() => {
		let e = c.current;
		c.current = r?.current || o.current, e !== c.current && a.onAnchorChange(c.current);
	}), r ? null : /* @__PURE__ */ (0, R.jsx)(U.div, {
		...i,
		ref: s
	});
});
Ra.displayName = La;
var za = "PopperContent", [Ba, Va] = Ma(za), Ha = I.forwardRef((e, t) => {
	let { __scopePopper: n, side: r = "bottom", sideOffset: i = 0, align: a = "center", alignOffset: o = 0, arrowPadding: s = 0, avoidCollisions: c = !0, collisionBoundary: l = [], collisionPadding: u = 0, sticky: d = "partial", hideWhenDetached: f = !1, updatePositionStrategy: p = "optimized", onPlaced: m, ...h } = e, g = Fa(za, n), [_, v] = I.useState(null), y = H(t, (e) => v(e)), [b, x] = I.useState(null), S = Aa(b), C = S?.width ?? 0, w = S?.height ?? 0, T = r + (a === "center" ? "" : "-" + a), E = typeof u == "number" ? u : {
		top: 0,
		right: 0,
		bottom: 0,
		left: 0,
		...u
	}, D = Array.isArray(l) ? l : [l], ee = D.length > 0, O = {
		padding: E,
		boundary: D.filter(Ka),
		altBoundary: ee
	}, { refs: k, floatingStyles: te, placement: A, isPositioned: j, middlewareData: ne } = va({
		strategy: "fixed",
		placement: T,
		whileElementsMounted: (...e) => ia(...e, { animationFrame: p === "always" }),
		elements: { reference: g.anchor },
		middleware: [
			ba({
				mainAxis: i + w,
				alignmentAxis: o
			}),
			c && xa({
				mainAxis: !0,
				crossAxis: !1,
				limiter: d === "partial" ? Sa() : void 0,
				...O
			}),
			c && Ca({ ...O }),
			wa({
				...O,
				apply: ({ elements: e, rects: t, availableWidth: n, availableHeight: r }) => {
					let { width: i, height: a } = t.reference, o = e.floating.style;
					o.setProperty("--radix-popper-available-width", `${n}px`), o.setProperty("--radix-popper-available-height", `${r}px`), o.setProperty("--radix-popper-anchor-width", `${i}px`), o.setProperty("--radix-popper-anchor-height", `${a}px`);
				}
			}),
			b && Ea({
				element: b,
				padding: s
			}),
			qa({
				arrowWidth: C,
				arrowHeight: w
			}),
			f && Ta({
				strategy: "referenceHidden",
				...O
			})
		]
	}), [re, ie] = Ja(A), ae = Bn(m);
	br(() => {
		j && ae?.();
	}, [j, ae]);
	let oe = ne.arrow?.x, se = ne.arrow?.y, ce = ne.arrow?.centerOffset !== 0, [le, ue] = I.useState();
	return br(() => {
		_ && ue(window.getComputedStyle(_).zIndex);
	}, [_]), /* @__PURE__ */ (0, R.jsx)("div", {
		ref: k.setFloating,
		"data-radix-popper-content-wrapper": "",
		style: {
			...te,
			transform: j ? te.transform : "translate(0, -200%)",
			minWidth: "max-content",
			zIndex: le,
			"--radix-popper-transform-origin": [ne.transformOrigin?.x, ne.transformOrigin?.y].join(" "),
			...ne.hide?.referenceHidden && {
				visibility: "hidden",
				pointerEvents: "none"
			}
		},
		dir: e.dir,
		children: /* @__PURE__ */ (0, R.jsx)(Ba, {
			scope: n,
			placedSide: re,
			onArrowChange: x,
			arrowX: oe,
			arrowY: se,
			shouldHideArrow: ce,
			children: /* @__PURE__ */ (0, R.jsx)(U.div, {
				"data-side": re,
				"data-align": ie,
				...h,
				ref: y,
				style: {
					...h.style,
					animation: j ? void 0 : "none"
				}
			})
		})
	});
});
Ha.displayName = za;
var Ua = "PopperArrow", Wa = {
	top: "bottom",
	right: "left",
	bottom: "top",
	left: "right"
}, Ga = I.forwardRef(function(e, t) {
	let { __scopePopper: n, ...r } = e, i = Va(Ua, n), a = Wa[i.placedSide];
	return /* @__PURE__ */ (0, R.jsx)("span", {
		ref: i.onArrowChange,
		style: {
			position: "absolute",
			left: i.arrowX,
			top: i.arrowY,
			[a]: 0,
			transformOrigin: {
				top: "",
				right: "0 0",
				bottom: "center 0",
				left: "100% 0"
			}[i.placedSide],
			transform: {
				top: "translateY(100%)",
				right: "translateY(50%) rotate(90deg) translateX(-50%)",
				bottom: "rotate(180deg)",
				left: "translateY(50%) rotate(-90deg) translateX(50%)"
			}[i.placedSide],
			visibility: i.shouldHideArrow ? "hidden" : void 0
		},
		children: /* @__PURE__ */ (0, R.jsx)(ka, {
			...r,
			ref: t,
			style: {
				...r.style,
				display: "block"
			}
		})
	});
});
Ga.displayName = Ua;
function Ka(e) {
	return e !== null;
}
var qa = (e) => ({
	name: "transformOrigin",
	options: e,
	fn(t) {
		let { placement: n, rects: r, middlewareData: i } = t, a = i.arrow?.centerOffset !== 0, o = a ? 0 : e.arrowWidth, s = a ? 0 : e.arrowHeight, [c, l] = Ja(n), u = {
			start: "0%",
			center: "50%",
			end: "100%"
		}[l], d = (i.arrow?.x ?? 0) + o / 2, f = (i.arrow?.y ?? 0) + s / 2, p = "", m = "";
		return c === "bottom" ? (p = a ? u : `${d}px`, m = `${-s}px`) : c === "top" ? (p = a ? u : `${d}px`, m = `${r.floating.height + s}px`) : c === "right" ? (p = `${-s}px`, m = a ? u : `${f}px`) : c === "left" && (p = `${r.floating.width + s}px`, m = a ? u : `${f}px`), { data: {
			x: p,
			y: m
		} };
	}
});
function Ja(e) {
	let [t, n = "center"] = e.split("-");
	return [t, n];
}
var Ya = Ia, Xa = Ra, Za = Ha, Qa = Ga, $a = "Portal", eo = I.forwardRef((e, t) => {
	let { container: n, ...r } = e, [i, a] = I.useState(!1);
	br(() => a(!0), []);
	let o = n || i && globalThis?.document?.body;
	return o ? Tt.createPortal(/* @__PURE__ */ (0, R.jsx)(U.div, {
		...r,
		ref: t
	}), o) : null;
});
eo.displayName = $a;
//#endregion
//#region ../node_modules/@radix-ui/react-presence/dist/index.mjs
function to(e, t) {
	return I.useReducer((e, n) => t[e][n] ?? e, e);
}
var no = (e) => {
	let { present: t, children: n } = e, r = ro(t), i = typeof n == "function" ? n({ present: r.isPresent }) : I.Children.only(n), a = H(r.ref, ao(i));
	return typeof n == "function" || r.isPresent ? I.cloneElement(i, { ref: a }) : null;
};
no.displayName = "Presence";
function ro(e) {
	let [t, n] = I.useState(), r = I.useRef(null), i = I.useRef(e), a = I.useRef("none"), [o, s] = to(e ? "mounted" : "unmounted", {
		mounted: {
			UNMOUNT: "unmounted",
			ANIMATION_OUT: "unmountSuspended"
		},
		unmountSuspended: {
			MOUNT: "mounted",
			ANIMATION_END: "unmounted"
		},
		unmounted: { MOUNT: "mounted" }
	});
	return I.useEffect(() => {
		let e = io(r.current);
		a.current = o === "mounted" ? e : "none";
	}, [o]), br(() => {
		let t = r.current, n = i.current;
		if (n !== e) {
			let r = a.current, o = io(t);
			e ? s("MOUNT") : o === "none" || t?.display === "none" ? s("UNMOUNT") : s(n && r !== o ? "ANIMATION_OUT" : "UNMOUNT"), i.current = e;
		}
	}, [e, s]), br(() => {
		if (t) {
			let e, n = t.ownerDocument.defaultView ?? window, o = (a) => {
				let o = io(r.current).includes(CSS.escape(a.animationName));
				if (a.target === t && o && (s("ANIMATION_END"), !i.current)) {
					let r = t.style.animationFillMode;
					t.style.animationFillMode = "forwards", e = n.setTimeout(() => {
						t.style.animationFillMode === "forwards" && (t.style.animationFillMode = r);
					});
				}
			}, c = (e) => {
				e.target === t && (a.current = io(r.current));
			};
			return t.addEventListener("animationstart", c), t.addEventListener("animationcancel", o), t.addEventListener("animationend", o), () => {
				n.clearTimeout(e), t.removeEventListener("animationstart", c), t.removeEventListener("animationcancel", o), t.removeEventListener("animationend", o);
			};
		}
		s("ANIMATION_END");
	}, [t, s]), {
		isPresent: ["mounted", "unmountSuspended"].includes(o),
		ref: I.useCallback((e) => {
			r.current = e ? getComputedStyle(e) : null, n(e);
		}, [])
	};
}
function io(e) {
	return e?.animationName || "none";
}
function ao(e) {
	let t = Object.getOwnPropertyDescriptor(e.props, "ref")?.get, n = t && "isReactWarning" in t && t.isReactWarning;
	return n ? e.ref : (t = Object.getOwnPropertyDescriptor(e, "ref")?.get, n = t && "isReactWarning" in t && t.isReactWarning, n ? e.props.ref : e.props.ref || e.ref);
}
//#endregion
//#region ../node_modules/@radix-ui/react-use-controllable-state/dist/index.mjs
var oo = I.useInsertionEffect || br;
function so({ prop: e, defaultProp: t, onChange: n = () => {}, caller: r }) {
	let [i, a, o] = co({
		defaultProp: t,
		onChange: n
	}), s = e !== void 0, c = s ? e : i;
	{
		let t = I.useRef(e !== void 0);
		I.useEffect(() => {
			let e = t.current;
			e !== s && console.warn(`${r} is changing from ${e ? "controlled" : "uncontrolled"} to ${s ? "controlled" : "uncontrolled"}. Components should not switch from controlled to uncontrolled (or vice versa). Decide between using a controlled or uncontrolled value for the lifetime of the component.`), t.current = s;
		}, [s, r]);
	}
	return [c, I.useCallback((t) => {
		if (s) {
			let n = lo(t) ? t(e) : t;
			n !== e && o.current?.(n);
		} else a(t);
	}, [
		s,
		e,
		a,
		o
	])];
}
function co({ defaultProp: e, onChange: t }) {
	let [n, r] = I.useState(e), i = I.useRef(n), a = I.useRef(t);
	return oo(() => {
		a.current = t;
	}, [t]), I.useEffect(() => {
		i.current !== n && (a.current?.(n), i.current = n);
	}, [n, i]), [
		n,
		r,
		a
	];
}
function lo(e) {
	return typeof e == "function";
}
//#endregion
//#region ../node_modules/aria-hidden/dist/es2015/index.js
var uo = function(e) {
	return typeof document > "u" ? null : (Array.isArray(e) ? e[0] : e).ownerDocument.body;
}, fo = /* @__PURE__ */ new WeakMap(), po = /* @__PURE__ */ new WeakMap(), mo = {}, ho = 0, go = function(e) {
	return e && (e.host || go(e.parentNode));
}, _o = function(e, t) {
	return t.map(function(t) {
		if (e.contains(t)) return t;
		var n = go(t);
		return n && e.contains(n) ? n : (console.error("aria-hidden", t, "in not contained inside", e, ". Doing nothing"), null);
	}).filter(function(e) {
		return !!e;
	});
}, vo = function(e, t, n, r) {
	var i = _o(t, Array.isArray(e) ? e : [e]);
	mo[n] || (mo[n] = /* @__PURE__ */ new WeakMap());
	var a = mo[n], o = [], s = /* @__PURE__ */ new Set(), c = new Set(i), l = function(e) {
		e && !s.has(e) && (s.add(e), l(e.parentNode));
	};
	i.forEach(l);
	var u = function(e) {
		e && !c.has(e) && Array.prototype.forEach.call(e.children, function(e) {
			if (s.has(e)) u(e);
			else try {
				var t = e.getAttribute(r), i = t !== null && t !== "false", c = (fo.get(e) || 0) + 1, l = (a.get(e) || 0) + 1;
				fo.set(e, c), a.set(e, l), o.push(e), c === 1 && i && po.set(e, !0), l === 1 && e.setAttribute(n, "true"), i || e.setAttribute(r, "true");
			} catch (t) {
				console.error("aria-hidden: cannot operate on ", e, t);
			}
		});
	};
	return u(t), s.clear(), ho++, function() {
		o.forEach(function(e) {
			var t = fo.get(e) - 1, i = a.get(e) - 1;
			fo.set(e, t), a.set(e, i), t || (po.has(e) || e.removeAttribute(r), po.delete(e)), i || e.removeAttribute(n);
		}), ho--, ho || (fo = /* @__PURE__ */ new WeakMap(), fo = /* @__PURE__ */ new WeakMap(), po = /* @__PURE__ */ new WeakMap(), mo = {});
	};
}, yo = function(e, t, n) {
	n === void 0 && (n = "data-aria-hidden");
	var r = Array.from(Array.isArray(e) ? e : [e]), i = t || uo(e);
	return i ? (r.push.apply(r, Array.from(i.querySelectorAll("[aria-live], script"))), vo(r, i, n, "aria-hidden")) : function() {
		return null;
	};
}, $ = function() {
	return $ = Object.assign || function(e) {
		for (var t, n = 1, r = arguments.length; n < r; n++) for (var i in t = arguments[n], t) Object.prototype.hasOwnProperty.call(t, i) && (e[i] = t[i]);
		return e;
	}, $.apply(this, arguments);
};
function bo(e, t) {
	var n = {};
	for (var r in e) Object.prototype.hasOwnProperty.call(e, r) && t.indexOf(r) < 0 && (n[r] = e[r]);
	if (e != null && typeof Object.getOwnPropertySymbols == "function") for (var i = 0, r = Object.getOwnPropertySymbols(e); i < r.length; i++) t.indexOf(r[i]) < 0 && Object.prototype.propertyIsEnumerable.call(e, r[i]) && (n[r[i]] = e[r[i]]);
	return n;
}
function xo(e, t, n, r) {
	function i(e) {
		return e instanceof n ? e : new n(function(t) {
			t(e);
		});
	}
	return new (n ||= Promise)(function(n, a) {
		function o(e) {
			try {
				c(r.next(e));
			} catch (e) {
				a(e);
			}
		}
		function s(e) {
			try {
				c(r.throw(e));
			} catch (e) {
				a(e);
			}
		}
		function c(e) {
			e.done ? n(e.value) : i(e.value).then(o, s);
		}
		c((r = r.apply(e, t || [])).next());
	});
}
function So(e, t) {
	var n = {
		label: 0,
		sent: function() {
			if (a[0] & 1) throw a[1];
			return a[1];
		},
		trys: [],
		ops: []
	}, r, i, a, o = Object.create((typeof Iterator == "function" ? Iterator : Object).prototype);
	return o.next = s(0), o.throw = s(1), o.return = s(2), typeof Symbol == "function" && (o[Symbol.iterator] = function() {
		return this;
	}), o;
	function s(e) {
		return function(t) {
			return c([e, t]);
		};
	}
	function c(s) {
		if (r) throw TypeError("Generator is already executing.");
		for (; o && (o = 0, s[0] && (n = 0)), n;) try {
			if (r = 1, i && (a = s[0] & 2 ? i.return : s[0] ? i.throw || ((a = i.return) && a.call(i), 0) : i.next) && !(a = a.call(i, s[1])).done) return a;
			switch (i = 0, a && (s = [s[0] & 2, a.value]), s[0]) {
				case 0:
				case 1:
					a = s;
					break;
				case 4: return n.label++, {
					value: s[1],
					done: !1
				};
				case 5:
					n.label++, i = s[1], s = [0];
					continue;
				case 7:
					s = n.ops.pop(), n.trys.pop();
					continue;
				default:
					if (a = n.trys, !(a = a.length > 0 && a[a.length - 1]) && (s[0] === 6 || s[0] === 2)) {
						n = 0;
						continue;
					}
					if (s[0] === 3 && (!a || s[1] > a[0] && s[1] < a[3])) {
						n.label = s[1];
						break;
					}
					if (s[0] === 6 && n.label < a[1]) {
						n.label = a[1], a = s;
						break;
					}
					if (a && n.label < a[2]) {
						n.label = a[2], n.ops.push(s);
						break;
					}
					a[2] && n.ops.pop(), n.trys.pop();
					continue;
			}
			s = t.call(e, n);
		} catch (e) {
			s = [6, e], i = 0;
		} finally {
			r = a = 0;
		}
		if (s[0] & 5) throw s[1];
		return {
			value: s[0] ? s[1] : void 0,
			done: !0
		};
	}
}
function Co(e, t) {
	var n = typeof Symbol == "function" && e[Symbol.iterator];
	if (!n) return e;
	var r = n.call(e), i, a = [], o;
	try {
		for (; (t === void 0 || t-- > 0) && !(i = r.next()).done;) a.push(i.value);
	} catch (e) {
		o = { error: e };
	} finally {
		try {
			i && !i.done && (n = r.return) && n.call(r);
		} finally {
			if (o) throw o.error;
		}
	}
	return a;
}
function wo() {
	for (var e = [], t = 0; t < arguments.length; t++) e = e.concat(Co(arguments[t]));
	return e;
}
function To(e, t, n) {
	if (n || arguments.length === 2) for (var r = 0, i = t.length, a; r < i; r++) (a || !(r in t)) && (a ||= Array.prototype.slice.call(t, 0, r), a[r] = t[r]);
	return e.concat(a || Array.prototype.slice.call(t));
}
//#endregion
//#region ../node_modules/react-remove-scroll-bar/dist/es2015/constants.js
var Eo = "right-scroll-bar-position", Do = "width-before-scroll-bar", Oo = "with-scroll-bars-hidden", ko = "--removed-body-scroll-bar-size";
//#endregion
//#region ../node_modules/use-callback-ref/dist/es2015/assignRef.js
function Ao(e, t) {
	return typeof e == "function" ? e(t) : e && (e.current = t), e;
}
//#endregion
//#region ../node_modules/use-callback-ref/dist/es2015/useRef.js
function jo(e, t) {
	var n = (0, I.useState)(function() {
		return {
			value: e,
			callback: t,
			facade: {
				get current() {
					return n.value;
				},
				set current(e) {
					var t = n.value;
					t !== e && (n.value = e, n.callback(e, t));
				}
			}
		};
	})[0];
	return n.callback = t, n.facade;
}
//#endregion
//#region ../node_modules/use-callback-ref/dist/es2015/useMergeRef.js
var Mo = typeof window < "u" ? I.useLayoutEffect : I.useEffect, No = /* @__PURE__ */ new WeakMap();
function Po(e, t) {
	var n = jo(t || null, function(t) {
		return e.forEach(function(e) {
			return Ao(e, t);
		});
	});
	return Mo(function() {
		var t = No.get(n);
		if (t) {
			var r = new Set(t), i = new Set(e), a = n.current;
			r.forEach(function(e) {
				i.has(e) || Ao(e, null);
			}), i.forEach(function(e) {
				r.has(e) || Ao(e, a);
			});
		}
		No.set(n, e);
	}, [e]), n;
}
//#endregion
//#region ../node_modules/use-sidecar/dist/es2015/medium.js
function Fo(e) {
	return e;
}
function Io(e, t) {
	t === void 0 && (t = Fo);
	var n = [], r = !1;
	return {
		read: function() {
			if (r) throw Error("Sidecar: could not `read` from an `assigned` medium. `read` could be used only with `useMedium`.");
			return n.length ? n[n.length - 1] : e;
		},
		useMedium: function(e) {
			var i = t(e, r);
			return n.push(i), function() {
				n = n.filter(function(e) {
					return e !== i;
				});
			};
		},
		assignSyncMedium: function(e) {
			for (r = !0; n.length;) {
				var t = n;
				n = [], t.forEach(e);
			}
			n = {
				push: function(t) {
					return e(t);
				},
				filter: function() {
					return n;
				}
			};
		},
		assignMedium: function(e) {
			r = !0;
			var t = [];
			if (n.length) {
				var i = n;
				n = [], i.forEach(e), t = n;
			}
			var a = function() {
				var n = t;
				t = [], n.forEach(e);
			}, o = function() {
				return Promise.resolve().then(a);
			};
			o(), n = {
				push: function(e) {
					t.push(e), o();
				},
				filter: function(e) {
					return t = t.filter(e), n;
				}
			};
		}
	};
}
function Lo(e) {
	e === void 0 && (e = {});
	var t = Io(null);
	return t.options = $({
		async: !0,
		ssr: !1
	}, e), t;
}
//#endregion
//#region ../node_modules/use-sidecar/dist/es2015/exports.js
var Ro = function(e) {
	var t = e.sideCar, n = bo(e, ["sideCar"]);
	if (!t) throw Error("Sidecar: please provide `sideCar` property to import the right car");
	var r = t.read();
	if (!r) throw Error("Sidecar medium not found");
	return I.createElement(r, $({}, n));
};
Ro.isSideCarExport = !0;
function zo(e, t) {
	return e.useMedium(t), Ro;
}
//#endregion
//#region ../node_modules/react-remove-scroll/dist/es2015/medium.js
var Bo = Lo(), Vo = function() {}, Ho = I.forwardRef(function(e, t) {
	var n = I.useRef(null), r = I.useState({
		onScrollCapture: Vo,
		onWheelCapture: Vo,
		onTouchMoveCapture: Vo
	}), i = r[0], a = r[1], o = e.forwardProps, s = e.children, c = e.className, l = e.removeScrollBar, u = e.enabled, d = e.shards, f = e.sideCar, p = e.noRelative, m = e.noIsolation, h = e.inert, g = e.allowPinchZoom, _ = e.as, v = _ === void 0 ? "div" : _, y = e.gapMode, b = bo(e, [
		"forwardProps",
		"children",
		"className",
		"removeScrollBar",
		"enabled",
		"shards",
		"sideCar",
		"noRelative",
		"noIsolation",
		"inert",
		"allowPinchZoom",
		"as",
		"gapMode"
	]), x = f, S = Po([n, t]), C = $($({}, b), i);
	return I.createElement(I.Fragment, null, u && I.createElement(x, {
		sideCar: Bo,
		removeScrollBar: l,
		shards: d,
		noRelative: p,
		noIsolation: m,
		inert: h,
		setCallbacks: a,
		allowPinchZoom: !!g,
		lockRef: n,
		gapMode: y
	}), o ? I.cloneElement(I.Children.only(s), $($({}, C), { ref: S })) : I.createElement(v, $({}, C, {
		className: c,
		ref: S
	}), s));
});
Ho.defaultProps = {
	enabled: !0,
	removeScrollBar: !0,
	inert: !1
}, Ho.classNames = {
	fullWidth: Do,
	zeroRight: Eo
};
//#endregion
//#region ../node_modules/get-nonce/dist/es2015/index.js
var Uo = function() {
	if (typeof __webpack_nonce__ < "u") return __webpack_nonce__;
};
//#endregion
//#region ../node_modules/react-style-singleton/dist/es2015/singleton.js
function Wo() {
	if (!document) return null;
	var e = document.createElement("style");
	e.type = "text/css";
	var t = Uo();
	return t && e.setAttribute("nonce", t), e;
}
function Go(e, t) {
	e.styleSheet ? e.styleSheet.cssText = t : e.appendChild(document.createTextNode(t));
}
function Ko(e) {
	(document.head || document.getElementsByTagName("head")[0]).appendChild(e);
}
var qo = function() {
	var e = 0, t = null;
	return {
		add: function(n) {
			e == 0 && (t = Wo()) && (Go(t, n), Ko(t)), e++;
		},
		remove: function() {
			e--, !e && t && (t.parentNode && t.parentNode.removeChild(t), t = null);
		}
	};
}, Jo = function() {
	var e = qo();
	return function(t, n) {
		I.useEffect(function() {
			return e.add(t), function() {
				e.remove();
			};
		}, [t && n]);
	};
}, Yo = function() {
	var e = Jo();
	return function(t) {
		var n = t.styles, r = t.dynamic;
		return e(n, r), null;
	};
}, Xo = {
	left: 0,
	top: 0,
	right: 0,
	gap: 0
}, Zo = function(e) {
	return parseInt(e || "", 10) || 0;
}, Qo = function(e) {
	var t = window.getComputedStyle(document.body), n = t[e === "padding" ? "paddingLeft" : "marginLeft"], r = t[e === "padding" ? "paddingTop" : "marginTop"], i = t[e === "padding" ? "paddingRight" : "marginRight"];
	return [
		Zo(n),
		Zo(r),
		Zo(i)
	];
}, $o = function(e) {
	if (e === void 0 && (e = "margin"), typeof window > "u") return Xo;
	var t = Qo(e), n = document.documentElement.clientWidth, r = window.innerWidth;
	return {
		left: t[0],
		top: t[1],
		right: t[2],
		gap: Math.max(0, r - n + t[2] - t[0])
	};
}, es = Yo(), ts = "data-scroll-locked", ns = function(e, t, n, r) {
	var i = e.left, a = e.top, o = e.right, s = e.gap;
	return n === void 0 && (n = "margin"), `
  .${Oo} {
   overflow: hidden ${r};
   padding-right: ${s}px ${r};
  }
  body[${ts}] {
    overflow: hidden ${r};
    overscroll-behavior: contain;
    ${[
		t && `position: relative ${r};`,
		n === "margin" && `
    padding-left: ${i}px;
    padding-top: ${a}px;
    padding-right: ${o}px;
    margin-left:0;
    margin-top:0;
    margin-right: ${s}px ${r};
    `,
		n === "padding" && `padding-right: ${s}px ${r};`
	].filter(Boolean).join("")}
  }
  
  .${Eo} {
    right: ${s}px ${r};
  }
  
  .${Do} {
    margin-right: ${s}px ${r};
  }
  
  .${Eo} .${Eo} {
    right: 0 ${r};
  }
  
  .${Do} .${Do} {
    margin-right: 0 ${r};
  }
  
  body[${ts}] {
    ${ko}: ${s}px;
  }
`;
}, rs = function() {
	var e = parseInt(document.body.getAttribute("data-scroll-locked") || "0", 10);
	return isFinite(e) ? e : 0;
}, is = function() {
	I.useEffect(function() {
		return document.body.setAttribute(ts, (rs() + 1).toString()), function() {
			var e = rs() - 1;
			e <= 0 ? document.body.removeAttribute(ts) : document.body.setAttribute(ts, e.toString());
		};
	}, []);
}, as = function(e) {
	var t = e.noRelative, n = e.noImportant, r = e.gapMode, i = r === void 0 ? "margin" : r;
	is();
	var a = I.useMemo(function() {
		return $o(i);
	}, [i]);
	return I.createElement(es, { styles: ns(a, !t, i, n ? "" : "!important") });
}, os = !1;
if (typeof window < "u") try {
	var ss = Object.defineProperty({}, "passive", { get: function() {
		return os = !0, !0;
	} });
	window.addEventListener("test", ss, ss), window.removeEventListener("test", ss, ss);
} catch {
	os = !1;
}
var cs = os ? { passive: !1 } : !1, ls = function(e) {
	return e.tagName === "TEXTAREA";
}, us = function(e, t) {
	if (!(e instanceof Element)) return !1;
	var n = window.getComputedStyle(e);
	return n[t] !== "hidden" && !(n.overflowY === n.overflowX && !ls(e) && n[t] === "visible");
}, ds = function(e) {
	return us(e, "overflowY");
}, fs = function(e) {
	return us(e, "overflowX");
}, ps = function(e, t) {
	var n = t.ownerDocument, r = t;
	do {
		if (typeof ShadowRoot < "u" && r instanceof ShadowRoot && (r = r.host), gs(e, r)) {
			var i = _s(e, r);
			if (i[1] > i[2]) return !0;
		}
		r = r.parentNode;
	} while (r && r !== n.body);
	return !1;
}, ms = function(e) {
	return [
		e.scrollTop,
		e.scrollHeight,
		e.clientHeight
	];
}, hs = function(e) {
	return [
		e.scrollLeft,
		e.scrollWidth,
		e.clientWidth
	];
}, gs = function(e, t) {
	return e === "v" ? ds(t) : fs(t);
}, _s = function(e, t) {
	return e === "v" ? ms(t) : hs(t);
}, vs = function(e, t) {
	return e === "h" && t === "rtl" ? -1 : 1;
}, ys = function(e, t, n, r, i) {
	var a = vs(e, window.getComputedStyle(t).direction), o = a * r, s = n.target, c = t.contains(s), l = !1, u = o > 0, d = 0, f = 0;
	do {
		if (!s) break;
		var p = _s(e, s), m = p[0], h = p[1] - p[2] - a * m;
		(m || h) && gs(e, s) && (d += h, f += m);
		var g = s.parentNode;
		s = g && g.nodeType === Node.DOCUMENT_FRAGMENT_NODE ? g.host : g;
	} while (!c && s !== document.body || c && (t.contains(s) || t === s));
	return (u && (i && Math.abs(d) < 1 || !i && o > d) || !u && (i && Math.abs(f) < 1 || !i && -o > f)) && (l = !0), l;
}, bs = function(e) {
	return "changedTouches" in e ? [e.changedTouches[0].clientX, e.changedTouches[0].clientY] : [0, 0];
}, xs = function(e) {
	return [e.deltaX, e.deltaY];
}, Ss = function(e) {
	return e && "current" in e ? e.current : e;
}, Cs = function(e, t) {
	return e[0] === t[0] && e[1] === t[1];
}, ws = function(e) {
	return `
  .block-interactivity-${e} {pointer-events: none;}
  .allow-interactivity-${e} {pointer-events: all;}
`;
}, Ts = 0, Es = [];
function Ds(e) {
	var t = I.useRef([]), n = I.useRef([0, 0]), r = I.useRef(), i = I.useState(Ts++)[0], a = I.useState(Yo)[0], o = I.useRef(e);
	I.useEffect(function() {
		o.current = e;
	}, [e]), I.useEffect(function() {
		if (e.inert) {
			document.body.classList.add(`block-interactivity-${i}`);
			var t = To([e.lockRef.current], (e.shards || []).map(Ss), !0).filter(Boolean);
			return t.forEach(function(e) {
				return e.classList.add(`allow-interactivity-${i}`);
			}), function() {
				document.body.classList.remove(`block-interactivity-${i}`), t.forEach(function(e) {
					return e.classList.remove(`allow-interactivity-${i}`);
				});
			};
		}
	}, [
		e.inert,
		e.lockRef.current,
		e.shards
	]);
	var s = I.useCallback(function(e, t) {
		if ("touches" in e && e.touches.length === 2 || e.type === "wheel" && e.ctrlKey) return !o.current.allowPinchZoom;
		var i = bs(e), a = n.current, s = "deltaX" in e ? e.deltaX : a[0] - i[0], c = "deltaY" in e ? e.deltaY : a[1] - i[1], l, u = e.target, d = Math.abs(s) > Math.abs(c) ? "h" : "v";
		if ("touches" in e && d === "h" && u.type === "range") return !1;
		var f = window.getSelection(), p = f && f.anchorNode;
		if (p && (p === u || p.contains(u))) return !1;
		var m = ps(d, u);
		if (!m) return !0;
		if (m ? l = d : (l = d === "v" ? "h" : "v", m = ps(d, u)), !m) return !1;
		if (!r.current && "changedTouches" in e && (s || c) && (r.current = l), !l) return !0;
		var h = r.current || l;
		return ys(h, t, e, h === "h" ? s : c, !0);
	}, []), c = I.useCallback(function(e) {
		var n = e;
		if (Es.length && Es[Es.length - 1] === a) {
			var r = "deltaY" in n ? xs(n) : bs(n), i = t.current.filter(function(e) {
				return e.name === n.type && (e.target === n.target || n.target === e.shadowParent) && Cs(e.delta, r);
			})[0];
			if (i && i.should) n.cancelable && n.preventDefault();
			else if (!i) {
				var c = (o.current.shards || []).map(Ss).filter(Boolean).filter(function(e) {
					return e.contains(n.target);
				});
				(c.length > 0 ? s(n, c[0]) : !o.current.noIsolation) && n.cancelable && n.preventDefault();
			}
		}
	}, []), l = I.useCallback(function(e, n, r, i) {
		var a = {
			name: e,
			delta: n,
			target: r,
			should: i,
			shadowParent: Os(r)
		};
		t.current.push(a), setTimeout(function() {
			t.current = t.current.filter(function(e) {
				return e !== a;
			});
		}, 1);
	}, []), u = I.useCallback(function(e) {
		n.current = bs(e), r.current = void 0;
	}, []), d = I.useCallback(function(t) {
		l(t.type, xs(t), t.target, s(t, e.lockRef.current));
	}, []), f = I.useCallback(function(t) {
		l(t.type, bs(t), t.target, s(t, e.lockRef.current));
	}, []);
	I.useEffect(function() {
		return Es.push(a), e.setCallbacks({
			onScrollCapture: d,
			onWheelCapture: d,
			onTouchMoveCapture: f
		}), document.addEventListener("wheel", c, cs), document.addEventListener("touchmove", c, cs), document.addEventListener("touchstart", u, cs), function() {
			Es = Es.filter(function(e) {
				return e !== a;
			}), document.removeEventListener("wheel", c, cs), document.removeEventListener("touchmove", c, cs), document.removeEventListener("touchstart", u, cs);
		};
	}, []);
	var p = e.removeScrollBar, m = e.inert;
	return I.createElement(I.Fragment, null, m ? I.createElement(a, { styles: ws(i) }) : null, p ? I.createElement(as, {
		noRelative: e.noRelative,
		gapMode: e.gapMode
	}) : null);
}
function Os(e) {
	for (var t = null; e !== null;) e instanceof ShadowRoot && (t = e.host, e = e.host), e = e.parentNode;
	return t;
}
//#endregion
//#region ../node_modules/react-remove-scroll/dist/es2015/sidecar.js
var ks = zo(Bo, Ds), As = I.forwardRef(function(e, t) {
	return I.createElement(Ho, $({}, e, {
		ref: t,
		sideCar: ks
	}));
});
As.classNames = Ho.classNames;
//#endregion
//#region ../node_modules/@radix-ui/react-popover/dist/index.mjs
var js = "Popover", [Ms, Ns] = jn(js, [Na]), Ps = Na(), [Fs, Is] = Ms(js), Ls = (e) => {
	let { __scopePopover: t, children: n, open: r, defaultOpen: i, onOpenChange: a, modal: o = !1 } = e, s = Ps(t), c = I.useRef(null), [l, u] = I.useState(!1), [d, f] = so({
		prop: r,
		defaultProp: i ?? !1,
		onChange: a,
		caller: js
	});
	return /* @__PURE__ */ (0, R.jsx)(Ya, {
		...s,
		children: /* @__PURE__ */ (0, R.jsx)(Fs, {
			scope: t,
			contentId: Cr(),
			triggerRef: c,
			open: d,
			onOpenChange: f,
			onOpenToggle: I.useCallback(() => f((e) => !e), [f]),
			hasCustomAnchor: l,
			onCustomAnchorAdd: I.useCallback(() => u(!0), []),
			onCustomAnchorRemove: I.useCallback(() => u(!1), []),
			modal: o,
			children: n
		})
	});
};
Ls.displayName = js;
var Rs = "PopoverAnchor", zs = I.forwardRef((e, t) => {
	let { __scopePopover: n, ...r } = e, i = Is(Rs, n), a = Ps(n), { onCustomAnchorAdd: o, onCustomAnchorRemove: s } = i;
	return I.useEffect(() => (o(), () => s()), [o, s]), /* @__PURE__ */ (0, R.jsx)(Xa, {
		...a,
		...r,
		ref: t
	});
});
zs.displayName = Rs;
var Bs = "PopoverTrigger", Vs = I.forwardRef((e, t) => {
	let { __scopePopover: n, ...r } = e, i = Is(Bs, n), a = Ps(n), o = H(t, i.triggerRef), s = /* @__PURE__ */ (0, R.jsx)(U.button, {
		type: "button",
		"aria-haspopup": "dialog",
		"aria-expanded": i.open,
		"aria-controls": i.contentId,
		"data-state": ec(i.open),
		...r,
		ref: o,
		onClick: V(e.onClick, i.onOpenToggle)
	});
	return i.hasCustomAnchor ? s : /* @__PURE__ */ (0, R.jsx)(Xa, {
		asChild: !0,
		...a,
		children: s
	});
});
Vs.displayName = Bs;
var [Hs, Us] = Ms("PopoverPortal", { forceMount: void 0 }), Ws = "PopoverContent", Gs = I.forwardRef((e, t) => {
	let n = Us(Ws, e.__scopePopover), { forceMount: r = n.forceMount, ...i } = e, a = Is(Ws, e.__scopePopover);
	return /* @__PURE__ */ (0, R.jsx)(no, {
		present: r || a.open,
		children: a.modal ? /* @__PURE__ */ (0, R.jsx)(qs, {
			...i,
			ref: t
		}) : /* @__PURE__ */ (0, R.jsx)(Js, {
			...i,
			ref: t
		})
	});
});
Gs.displayName = Ws;
var Ks = /* @__PURE__ */ Nn("PopoverContent.RemoveScroll"), qs = I.forwardRef((e, t) => {
	let n = Is(Ws, e.__scopePopover), r = I.useRef(null), i = H(t, r), a = I.useRef(!1);
	return I.useEffect(() => {
		let e = r.current;
		if (e) return yo(e);
	}, []), /* @__PURE__ */ (0, R.jsx)(As, {
		as: Ks,
		allowPinchZoom: !0,
		children: /* @__PURE__ */ (0, R.jsx)(Ys, {
			...e,
			ref: i,
			trapFocus: n.open,
			disableOutsidePointerEvents: !0,
			onCloseAutoFocus: V(e.onCloseAutoFocus, (e) => {
				e.preventDefault(), a.current || n.triggerRef.current?.focus();
			}),
			onPointerDownOutside: V(e.onPointerDownOutside, (e) => {
				let t = e.detail.originalEvent, n = t.button === 0 && t.ctrlKey === !0, r = t.button === 2 || n;
				a.current = r;
			}, { checkForDefaultPrevented: !1 }),
			onFocusOutside: V(e.onFocusOutside, (e) => e.preventDefault(), { checkForDefaultPrevented: !1 })
		})
	});
}), Js = I.forwardRef((e, t) => {
	let n = Is(Ws, e.__scopePopover), r = I.useRef(!1), i = I.useRef(!1);
	return /* @__PURE__ */ (0, R.jsx)(Ys, {
		...e,
		ref: t,
		trapFocus: !1,
		disableOutsidePointerEvents: !1,
		onCloseAutoFocus: (t) => {
			e.onCloseAutoFocus?.(t), t.defaultPrevented || (r.current || n.triggerRef.current?.focus(), t.preventDefault()), r.current = !1, i.current = !1;
		},
		onInteractOutside: (t) => {
			e.onInteractOutside?.(t), t.defaultPrevented || (r.current = !0, t.detail.originalEvent.type === "pointerdown" && (i.current = !0));
			let a = t.target;
			n.triggerRef.current?.contains(a) && t.preventDefault(), t.detail.originalEvent.type === "focusin" && i.current && t.preventDefault();
		}
	});
}), Ys = I.forwardRef((e, t) => {
	let { __scopePopover: n, trapFocus: r, onOpenAutoFocus: i, onCloseAutoFocus: a, disableOutsidePointerEvents: o, onEscapeKeyDown: s, onPointerDownOutside: c, onFocusOutside: l, onInteractOutside: u, ...d } = e, f = Is(Ws, n), p = Ps(n);
	return nr(), /* @__PURE__ */ (0, R.jsx)(cr, {
		asChild: !0,
		loop: !0,
		trapped: r,
		onMountAutoFocus: i,
		onUnmountAutoFocus: a,
		children: /* @__PURE__ */ (0, R.jsx)(Jn, {
			asChild: !0,
			disableOutsidePointerEvents: o,
			onInteractOutside: u,
			onEscapeKeyDown: s,
			onPointerDownOutside: c,
			onFocusOutside: l,
			onDismiss: () => f.onOpenChange(!1),
			children: /* @__PURE__ */ (0, R.jsx)(Za, {
				"data-state": ec(f.open),
				role: "dialog",
				id: f.contentId,
				...p,
				...d,
				ref: t,
				style: {
					...d.style,
					"--radix-popover-content-transform-origin": "var(--radix-popper-transform-origin)",
					"--radix-popover-content-available-width": "var(--radix-popper-available-width)",
					"--radix-popover-content-available-height": "var(--radix-popper-available-height)",
					"--radix-popover-trigger-width": "var(--radix-popper-anchor-width)",
					"--radix-popover-trigger-height": "var(--radix-popper-anchor-height)"
				}
			})
		})
	});
}), Xs = "PopoverClose", Zs = I.forwardRef((e, t) => {
	let { __scopePopover: n, ...r } = e, i = Is(Xs, n);
	return /* @__PURE__ */ (0, R.jsx)(U.button, {
		type: "button",
		...r,
		ref: t,
		onClick: V(e.onClick, () => i.onOpenChange(!1))
	});
});
Zs.displayName = Xs;
var Qs = "PopoverArrow", $s = I.forwardRef((e, t) => {
	let { __scopePopover: n, ...r } = e, i = Ps(n);
	return /* @__PURE__ */ (0, R.jsx)(Qa, {
		...i,
		...r,
		ref: t
	});
});
$s.displayName = Qs;
function ec(e) {
	return e ? "open" : "closed";
}
var tc = Ls, nc = Vs, rc = Gs, ic = $s, ac = ({ message: e, trigger: t, initialVisibility: n = !1 }) => /* @__PURE__ */ (0, R.jsxs)(tc, {
	defaultOpen: n,
	children: [/* @__PURE__ */ (0, R.jsx)("div", {
		className: "flex justify-center",
		children: /* @__PURE__ */ (0, R.jsx)(nc, {
			asChild: !0,
			children: t
		})
	}), /* @__PURE__ */ (0, R.jsxs)(rc, {
		className: "sid-popover__container",
		sideOffset: 10,
		side: "bottom",
		children: [e, /* @__PURE__ */ (0, R.jsx)(ic, { className: "sid-popover__caret" })]
	})]
}), oc = ({ verificationService: e, initialVisibility: t = !1 }) => /* @__PURE__ */ (0, R.jsx)(ac, {
	initialVisibility: t,
	trigger: /* @__PURE__ */ (0, R.jsx)("button", {
		type: "button",
		className: "sid-h-btn-link-like sid-link sid-how-does-verifying-work-hoverable",
		children: /* @__PURE__ */ (0, R.jsx)(P, { id: "howDoesVerifyingWork" })
	}),
	message: /* @__PURE__ */ (0, R.jsxs)("div", { children: [
		/* @__PURE__ */ (0, R.jsx)(P, { id: "step.personalInfo.howDoesVerifyingWorkDetails" }),
		"\xA0",
		/* @__PURE__ */ (0, R.jsx)(Bt, { verificationService: e })
	] })
}), sc = (e) => {
	let t = ce(), n = ve(), r = E(() => n.remainingRewardCodes, null);
	return typeof r == "number" && r > 0 ? /* @__PURE__ */ (0, R.jsxs)("div", {
		className: "sid-rewards-remaining",
		role: "note",
		children: [
			/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-md" }),
			/* @__PURE__ */ (0, R.jsx)(F, {
				id: "lowRewardPool",
				defaultMessage: t?.lowRewardPool,
				values: { offersRemaining: r }
			}),
			/* @__PURE__ */ (0, R.jsx)("div", { className: "sid-l-space-top-sm" })
		]
	}) : null;
}, cc = (e) => e !== void 0, lc = ({ verificationService: e, classNameIdentifier: t = void 0 }) => {
	let { verificationResponse: n } = e, r = cc(n) ? Ye(n) : !1;
	return /* @__PURE__ */ (0, R.jsx)("div", {
		className: "sid-personal-info-header",
		children: /* @__PURE__ */ (0, R.jsxs)(On, {
			verificationService: e,
			title: /* @__PURE__ */ (0, R.jsx)(P, { id: r ? "step.personalInfo.tryAgain.title" : "step.personalInfo.title" }),
			classNameIdentifier: t,
			children: [
				/* @__PURE__ */ (0, R.jsx)("div", {
					className: `sid-header__subtitle sid-l-horz-center ${r ? "sid-header__subtitle--error" : ""}`,
					children: /* @__PURE__ */ (0, R.jsx)(F, { id: r ? "step.personalInfo.tryAgain.subtitle" : "step.personalInfo.subtitle" })
				}),
				/* @__PURE__ */ (0, R.jsx)("div", {
					className: "sid-header__how-verifying-works sid-l-horz-center",
					children: !r && /* @__PURE__ */ (0, R.jsxs)(R.Fragment, { children: [/* @__PURE__ */ (0, R.jsx)(oc, { verificationService: e }), /* @__PURE__ */ (0, R.jsx)(sc, { verificationService: e })] })
				}),
				/* @__PURE__ */ (0, R.jsx)("div", {
					className: "sid-h-medium-text sid-l-space-btm-sm sid-l-space-top-sm",
					children: /* @__PURE__ */ (0, R.jsx)(F, { id: "requiredFields" })
				})
			]
		})
	});
}, uc = () => ({ isEmbedded: !!g("verificationIframeUid") }), dc = ({ layout: e, children: t, verificationService: n, renderAsLandingPage: r }) => {
	let { isEmbedded: i } = uc();
	return !r || i ? /* @__PURE__ */ (0, R.jsx)(R.Fragment, { children: t }) : /* @__PURE__ */ (0, R.jsx)("div", {
		className: `sid-layout sid-layout--${e}`,
		children: /* @__PURE__ */ (0, R.jsxs)("div", {
			className: "sid-layout__container",
			children: [e === "fullRight" && /* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-layout__content",
				children: /* @__PURE__ */ (0, R.jsx)(lc, {
					verificationService: n,
					classNameIdentifier: "landing"
				})
			}), /* @__PURE__ */ (0, R.jsx)("div", {
				className: "sid-layout__form-container",
				children: /* @__PURE__ */ (0, R.jsx)("div", {
					className: "sid-layout__form",
					children: t
				})
			})]
		})
	});
}, fc = ({ children: e }) => /* @__PURE__ */ (0, R.jsx)("div", {
	className: "sid sid-form-wrapper",
	children: e
}), pc = ({ locale: e, programTheme: t, verificationService: n, programId: r }) => {
	let i = ut(), { renderAs: a, _launchDarklyUserTargeting: c } = D(), l = ge() ?? t, m = ve(), h = le(), { isLoading: g, loadingStep: _ } = se(), v = de(A, he), y = (0, I.useMemo)(() => v ? {
		...n.verificationResponse,
		...v
	} : n.verificationResponse, [v, n.verificationResponse]), b = (0, I.useMemo)(() => ({
		...n,
		programTheme: l,
		verificationResponse: y,
		formValidationOptions: Mt(m, y, n.viewModel)
	}), [
		n,
		l,
		m,
		y
	]), x = l?.themeChoices?.landingPage?.layout || "center", S = ft();
	I.useEffect(() => {
		try {
			if (S && b && b.viewModel) {
				let e = (0, Dt.default)(S);
				o(w.flags, e);
				let t = b.viewModel.metadata || {}, n = u(t, (t) => {
					t.flags = e;
				}), r = u(b.viewModel, (e) => {
					e.metadata = n;
				});
				b.updateViewModel(r);
			}
		} catch (e) {
			M.error(e);
		}
	}, []), I.useEffect(() => {
		if (h && c && i) {
			let e = {
				kind: "multi",
				user: {
					key: h,
					locale: b.verificationResponse.locale,
					segment: b.verificationResponse.segment,
					installType: Ne()
				},
				program: { key: r }
			};
			i.identify(e);
		}
	}, [h, i]), I.useEffect(() => {
		try {
			D()._launchDarklyFlagCb(S);
		} catch {}
	}, [S]);
	let C = ce(), T = de(A, re), E = {
		...C,
		...(0, Et.default)(p(e)),
		...(0, Et.default)(T?.[e] ?? {})
	};
	return /* @__PURE__ */ (0, R.jsx)(vt, {
		locale: "en",
		messages: E,
		textComponent: En,
		children: /* @__PURE__ */ (0, R.jsx)(jt, {
			themeChoices: l?.themeChoices,
			customCssFromOptions: D().customCss,
			children: /* @__PURE__ */ (0, R.jsx)("div", {
				className: `${Ot.default.isRtlLang(f(e)) ? "sid-rtl" : "sid-ltr"} sid-locale-${e}`,
				children: /* @__PURE__ */ (0, R.jsx)(fc, { children: /* @__PURE__ */ (0, R.jsx)(dc, {
					layout: x,
					verificationService: b,
					renderAsLandingPage: a === "landingPage",
					children: /* @__PURE__ */ (0, R.jsx)(St, {
						i18n: d,
						children: /* @__PURE__ */ (0, R.jsx)(I.Suspense, {
							fallback: /* @__PURE__ */ (0, R.jsx)(zt, { step: _ }),
							children: g ? /* @__PURE__ */ (0, R.jsx)(zt, { step: _ }) : Re("mockStep") === Se.loading ? /* @__PURE__ */ (0, R.jsx)(zt, { step: Re(s) }) : /* @__PURE__ */ (0, R.jsxs)("div", { children: [!D().hideTestModeFlag && /* @__PURE__ */ (0, R.jsx)(Dn, { verificationService: b }), /* @__PURE__ */ (0, R.jsx)(Tn, {
								stepToLoad: b.overrideStep || b.verificationResponse?.currentStep,
								verificationService: b
							})] })
						})
					})
				}) })
			})
		})
	}, e);
}, mc = () => {
	let e = null;
	document.addEventListener("keydown", (t) => {
		if (t.key !== "Tab") return;
		let n = document.querySelectorAll("button, .sid-link, input, select, textarea, [tabindex]:not([tabindex=\"-1\"]");
		e = n[n.length - 1], e && !t.shiftKey && document.activeElement === e && (ze({
			type: "focus",
			focusOn: "firstElement"
		}), t.preventDefault());
	}), window.addEventListener("message", (t) => {
		t.data.focusOn === "lastElement" && e && e.focus();
	}), ze({
		type: "focus",
		focusOn: "firstElement"
	});
}, hc = () => {
	window.addEventListener("message", (e) => {
		e.data.isInLightBox === "true" && mc();
	});
}, gc = class extends I.Component {
	verificationService;
	constructor(e) {
		super(e), M.info("NewVerificationComponent: constructing"), this.props.trackingId && this.props.trackingId.length ? M.info(`Attaching a trackingId to this verification request ${this.props.trackingId}`) : M.info("No trackingId to associate with the verification request");
	}
	componentDidMount() {
		ee(), hc(), De((e) => {
			switch (e.data.action) {
				case "setViewModel":
					it(e.data.viewModel, {
						partial: !0,
						metadataCheck: !0,
						externalUserIdCheck: !0
					});
					break;
				case "setOptions": T(e.data.options);
			}
		}), M.info("NewVerificationComponent: fetchNewVerificationRequest");
		let e = E(() => this.props.verificationService.verificationResponse.segment);
		this.props.verificationService.fetchNewVerificationRequest(this.props.programId, e, this.props.verificationService.previousViewModel, this.props.trackingId);
	}
	render() {
		let { viewModel: e } = this.props.verificationService, t = b(e), { programTheme: n } = this.props.verificationService, { verificationResponse: r } = this.props.verificationService;
		return M.info("NewVerificationComponent: verificationResponse, viewModel", r, e), M.info(`NewVerificationComponent: locale: ${t}, currentStep: ${r?.currentStep}`), /* @__PURE__ */ (0, R.jsx)(pc, {
			locale: t,
			programTheme: n,
			verificationService: this.props.verificationService,
			programId: this.props.programId
		});
	}
}, _c = ne((e, t) => ({ ...e }), (e, t) => ({
	dispatch: e,
	fetchNewVerificationRequest: Ge(e),
	fetchExistingVerificationRequest: at(e),
	updateViewModel: et(e),
	updateLocale: qe(e, t.programId),
	updateProgramTheme: rt(e),
	updateFieldValidationErrors: Ke(e),
	resetState: $e(e)
}), (e, t, n) => {
	let { dispatch: r, ...i } = t, { programTheme: a } = e;
	return {
		verificationService: {
			...e,
			...i,
			submitStep: st(r, a)
		},
		...n
	};
})(gc), vc = (e) => ({
	kind: "program",
	key: e
}), yc = ({ programId: e, children: t }) => /* @__PURE__ */ (0, R.jsx)(dt, {
	clientSideID: "6530161f9ff41712a2eef741",
	context: vc(e),
	flags: pt,
	reactOptions: { useCamelCaseFlagKeys: !1 },
	options: { streaming: !1 },
	children: t
}), bc = ({ programId: e }) => {
	let t = mt("hc-my-sheer-id-theme-builder") === !0;
	return (0, I.useEffect)(() => {
		if (!t || !e) return;
		let n = !0;
		return je.fetchProgramBranding(e).then((e) => {
			n && fe(e);
		}).catch(() => void 0), () => {
			n = !1, _e();
		};
	}, [t, e]), null;
}, xc = Xe();
o(w.jslibVersionActual, E(() => Fe(), "?")), o(w.clientVersion, E(() => Fe(), "?"));
var Sc = I.forwardRef(({ programId: e, trackingId: t = void 0 }, n) => {
	try {
		Ve();
	} catch (e) {
		M.warn("Failed to add predefined hooks", e);
	}
	return (0, I.useEffect)(() => {
		a();
	}), xc.dispatch({
		programId: e,
		type: "PROGRAM_ID"
	}), n && (n.current = {
		refresh: I.useCallback(() => xc.dispatch({ type: "FORCE_UPDATE" }), []),
		reset: I.useCallback(() => xc.dispatch({ type: "RESET_STATE" }), [])
	}), /* @__PURE__ */ (0, R.jsx)(me, {
		store: xc,
		children: /* @__PURE__ */ (0, R.jsxs)(yc, {
			programId: e,
			children: [/* @__PURE__ */ (0, R.jsx)(bc, { programId: e }), /* @__PURE__ */ (0, R.jsx)(_c, {
				programId: e,
				trackingId: t
			})]
		})
	});
}), Cc = class e {
	element;
	programId;
	trackingId;
	viewModel;
	ref;
	constructor(n, r, i) {
		if (!(this instanceof e)) throw Error("Method \"render\" not found. Did you use the \"new\" keyword when instantiating VerificationForm?");
		M.info(`Constructing VerificationFormEs5 ${r}`), t(n), this.element = n, this.programId = r, this.trackingId = i, this.ref = I.createRef(), this.render();
	}
	refresh() {
		this.ref.current.refresh();
	}
	reset() {
		this.ref.current.reset();
	}
	render() {
		Tt.render(/* @__PURE__ */ (0, R.jsx)(Sc, {
			programId: this.programId,
			trackingId: this.trackingId,
			ref: this.ref
		}), this.element);
	}
	unmount() {
		Tt.unmountComponentAtNode(this.element);
	}
}, wc = async (e, t) => {
	if (!E(() => e.threatMetrixEnabled, !1)) return;
	let n = e.threatMetrixOrgId || "cnl2my47";
	try {
		let { ThreatMetrix: e } = await import(
			/* webpackChunkName: "Tmetrix" */
			"./chunk/ThreatMetrix-D_TbL50B.js"
);
		e !== void 0 && e.hasOwnProperty("profile") && typeof e.profile == "function" && e.profile("content.sheerid.com", n, t);
	} catch (e) {
		M.error(e, "Failed to collect ThreatMetrix device data");
	}
}, Tc = /* @__PURE__ */ new Map(), Ec = (e, t) => {
	let n = Tc.get(t);
	if (n) return n;
	let r = (async () => {
		let [, n, r] = await Promise.all([
			wc(e, t),
			lt(e, t),
			We(e, t)
		]);
		return {
			...r ? { fpSessionId: r } : {},
			...n ? { ipqsRequestId: n } : {}
		};
	})();
	return Tc.set(t, r), r;
}, Dc = async (e, t) => Ec(await je.fetchProgramConfiguration(t), e), Oc = (e, t) => {
	e.locale && e.messages && S(e), ae(e, t);
}, kc = {
	getMessages: _,
	setViewModel: it,
	resetViewModel: tt,
	setOptions: T,
	resetOptions: l,
	refreshStore: Ue,
	setMetadata: ct,
	getMetadata: Je,
	resetMetadata: He,
	conversion: Ae,
	overrideComponent: Pt,
	resetOverriddenComponents: It,
	postVerificationSizeUpdates: Ze,
	addHook: Be,
	hooks: Qe,
	VerificationForm: Cc,
	collectDeviceProfile: Dc,
	resetStore: nt,
	setProgramTheme: (e, t = { partial: !0 }) => {
		let n = Xe(), i = n.getState(), a = () => {
			let { programTheme: i, programConfiguration: a, programI18n: o } = ke(r(e));
			M.info("Setting programTheme", i), o && Oc(o, t.partial), a && oe(a, t.partial), rt(n.dispatch)(i, t.partial), j(i, t.partial);
		};
		i.isLoading ? Be({
			name: "ON_VERIFICATION_READY",
			callback: () => {
				a();
			}
		}) : a();
	}
};
//#endregion
export { Xt as A, zn as C, H as D, An as E, kt as F, Bt as M, zt as N, V as O, Lt as P, U as S, jn as T, Cr as _, xo as a, Jn as b, yo as c, eo as d, kc as default, Xa as f, Na as g, Ya as h, As as i, Ut as j, tn as k, so as l, Za as m, lc as n, So as o, Qa as p, sc as r, wo as s, Ec as t, no as u, cr as v, Nn as w, Bn as x, nr as y };
