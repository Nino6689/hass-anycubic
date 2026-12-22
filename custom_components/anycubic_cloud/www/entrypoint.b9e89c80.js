const e=globalThis,t=e.ShadowRoot&&(void 0===e.ShadyCSS||e.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,i=Symbol(),r=new WeakMap;let n=class{constructor(e,t,r){if(this._$cssResult$=!0,r!==i)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=t}get styleSheet(){let e=this.o;const i=this.t;if(t&&void 0===e){const t=void 0!==i&&1===i.length;t&&(e=r.get(i)),void 0===e&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),t&&r.set(i,e))}return e}toString(){return this.cssText}};const a=e=>new n("string"==typeof e?e:e+"",void 0,i),s=(e,...t)=>{const r=1===e.length?e[0]:t.reduce((t,i,r)=>t+(e=>{if(!0===e._$cssResult$)return e.cssText;if("number"==typeof e)return e;throw Error("Value passed to 'css' function must be a 'css' function result: "+e+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+e[r+1],e[0]);return new n(r,e,i)},o=t?e=>e:e=>e instanceof CSSStyleSheet?(e=>{let t="";for(const i of e.cssRules)t+=i.cssText;return a(t)})(e):e,{is:l,defineProperty:c,getOwnPropertyDescriptor:d,getOwnPropertyNames:p,getOwnPropertySymbols:u,getPrototypeOf:h}=Object,m=globalThis,g=m.trustedTypes,_=g?g.emptyScript:"",f=m.reactiveElementPolyfillSupport,b=(e,t)=>e,v={toAttribute(e,t){switch(t){case Boolean:e=e?_:null;break;case Object:case Array:e=null==e?e:JSON.stringify(e)}return e},fromAttribute(e,t){let i=e;switch(t){case Boolean:i=null!==e;break;case Number:i=null===e?null:Number(e);break;case Object:case Array:try{i=JSON.parse(e)}catch(e){i=null}}return i}},y=(e,t)=>!l(e,t),$={attribute:!0,type:String,converter:v,reflect:!1,useDefault:!1,hasChanged:y};Symbol.metadata??=Symbol("metadata"),m.litPropertyMetadata??=new WeakMap;let w=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,t=$){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(e,t),!t.noAccessor){const i=Symbol(),r=this.getPropertyDescriptor(e,i,t);void 0!==r&&c(this.prototype,e,r)}}static getPropertyDescriptor(e,t,i){const{get:r,set:n}=d(this.prototype,e)??{get(){return this[t]},set(e){this[t]=e}};return{get:r,set(t){const a=r?.call(this);n?.call(this,t),this.requestUpdate(e,a,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??$}static _$Ei(){if(this.hasOwnProperty(b("elementProperties")))return;const e=h(this);e.finalize(),void 0!==e.l&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(b("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(b("properties"))){const e=this.properties,t=[...p(e),...u(e)];for(const i of t)this.createProperty(i,e[i])}const e=this[Symbol.metadata];if(null!==e){const t=litPropertyMetadata.get(e);if(void 0!==t)for(const[e,i]of t)this.elementProperties.set(e,i)}this._$Eh=new Map;for(const[e,t]of this.elementProperties){const i=this._$Eu(e,t);void 0!==i&&this._$Eh.set(i,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){const t=[];if(Array.isArray(e)){const i=new Set(e.flat(1/0).reverse());for(const e of i)t.unshift(o(e))}else void 0!==e&&t.push(o(e));return t}static _$Eu(e,t){const i=t.attribute;return!1===i?void 0:"string"==typeof i?i:"string"==typeof e?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),void 0!==this.renderRoot&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){const e=new Map,t=this.constructor.elementProperties;for(const i of t.keys())this.hasOwnProperty(i)&&(e.set(i,this[i]),delete this[i]);e.size>0&&(this._$Ep=e)}createRenderRoot(){const i=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return((i,r)=>{if(t)i.adoptedStyleSheets=r.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(const t of r){const r=document.createElement("style"),n=e.litNonce;void 0!==n&&r.setAttribute("nonce",n),r.textContent=t.cssText,i.appendChild(r)}})(i,this.constructor.elementStyles),i}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,t,i){this._$AK(e,i)}_$ET(e,t){const i=this.constructor.elementProperties.get(e),r=this.constructor._$Eu(e,i);if(void 0!==r&&!0===i.reflect){const n=(void 0!==i.converter?.toAttribute?i.converter:v).toAttribute(t,i.type);this._$Em=e,null==n?this.removeAttribute(r):this.setAttribute(r,n),this._$Em=null}}_$AK(e,t){const i=this.constructor,r=i._$Eh.get(e);if(void 0!==r&&this._$Em!==r){const e=i.getPropertyOptions(r),n="function"==typeof e.converter?{fromAttribute:e.converter}:void 0!==e.converter?.fromAttribute?e.converter:v;this._$Em=r;const a=n.fromAttribute(t,e.type);this[r]=a??this._$Ej?.get(r)??a,this._$Em=null}}requestUpdate(e,t,i,r=!1,n){if(void 0!==e){const a=this.constructor;if(!1===r&&(n=this[e]),i??=a.getPropertyOptions(e),!((i.hasChanged??y)(n,t)||i.useDefault&&i.reflect&&n===this._$Ej?.get(e)&&!this.hasAttribute(a._$Eu(e,i))))return;this.C(e,t,i)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(e,t,{useDefault:i,reflect:r,wrapped:n},a){i&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,a??t??this[e]),!0!==n||void 0!==a)||(this._$AL.has(e)||(this.hasUpdated||i||(t=void 0),this._$AL.set(e,t)),!0===r&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}const e=this.scheduleUpdate();return null!=e&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[e,t]of this._$Ep)this[e]=t;this._$Ep=void 0}const e=this.constructor.elementProperties;if(e.size>0)for(const[t,i]of e){const{wrapped:e}=i,r=this[t];!0!==e||this._$AL.has(t)||void 0===r||this.C(t,void 0,i,r)}}let e=!1;const t=this._$AL;try{e=this.shouldUpdate(t),e?(this.willUpdate(t),this._$EO?.forEach(e=>e.hostUpdate?.()),this.update(t)):this._$EM()}catch(t){throw e=!1,this._$EM(),t}e&&this._$AE(t)}willUpdate(e){}_$AE(e){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(e){}firstUpdated(e){}};w.elementStyles=[],w.shadowRootOptions={mode:"open"},w[b("elementProperties")]=new Map,w[b("finalized")]=new Map,f?.({ReactiveElement:w}),(m.reactiveElementVersions??=[]).push("2.1.2");const x=globalThis,k=e=>e,A=x.trustedTypes,C=A?A.createPolicy("lit-html",{createHTML:e=>e}):void 0,S="$lit$",z=`lit$${Math.random().toFixed(9).slice(2)}$`,M="?"+z,L=`<${M}>`,E=document,H=()=>E.createComment(""),D=e=>null===e||"object"!=typeof e&&"function"!=typeof e,j=Array.isArray,V="[ \t\n\f\r]",P=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,T=/-->/g,I=/>/g,B=RegExp(`>|${V}(?:([^\\s"'>=/]+)(${V}*=${V}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),N=/'/g,O=/"/g,U=/^(?:script|style|textarea|title)$/i,F=e=>(t,...i)=>({_$litType$:e,strings:t,values:i}),R=F(1),Z=F(2),q=Symbol.for("lit-noChange"),K=Symbol.for("lit-nothing"),G=new WeakMap,W=E.createTreeWalker(E,129);function Y(e,t){if(!j(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==C?C.createHTML(t):t}const X=(e,t)=>{const i=e.length-1,r=[];let n,a=2===t?"<svg>":3===t?"<math>":"",s=P;for(let t=0;t<i;t++){const i=e[t];let o,l,c=-1,d=0;for(;d<i.length&&(s.lastIndex=d,l=s.exec(i),null!==l);)d=s.lastIndex,s===P?"!--"===l[1]?s=T:void 0!==l[1]?s=I:void 0!==l[2]?(U.test(l[2])&&(n=RegExp("</"+l[2],"g")),s=B):void 0!==l[3]&&(s=B):s===B?">"===l[0]?(s=n??P,c=-1):void 0===l[1]?c=-2:(c=s.lastIndex-l[2].length,o=l[1],s=void 0===l[3]?B:'"'===l[3]?O:N):s===O||s===N?s=B:s===T||s===I?s=P:(s=B,n=void 0);const p=s===B&&e[t+1].startsWith("/>")?" ":"";a+=s===P?i+L:c>=0?(r.push(o),i.slice(0,c)+S+i.slice(c)+z+p):i+z+(-2===c?t:p)}return[Y(e,a+(e[i]||"<?>")+(2===t?"</svg>":3===t?"</math>":"")),r]};class J{constructor({strings:e,_$litType$:t},i){let r;this.parts=[];let n=0,a=0;const s=e.length-1,o=this.parts,[l,c]=X(e,t);if(this.el=J.createElement(l,i),W.currentNode=this.el.content,2===t||3===t){const e=this.el.content.firstChild;e.replaceWith(...e.childNodes)}for(;null!==(r=W.nextNode())&&o.length<s;){if(1===r.nodeType){if(r.hasAttributes())for(const e of r.getAttributeNames())if(e.endsWith(S)){const t=c[a++],i=r.getAttribute(e).split(z),s=/([.?@])?(.*)/.exec(t);o.push({type:1,index:n,name:s[2],strings:i,ctor:"."===s[1]?re:"?"===s[1]?ne:"@"===s[1]?ae:ie}),r.removeAttribute(e)}else e.startsWith(z)&&(o.push({type:6,index:n}),r.removeAttribute(e));if(U.test(r.tagName)){const e=r.textContent.split(z),t=e.length-1;if(t>0){r.textContent=A?A.emptyScript:"";for(let i=0;i<t;i++)r.append(e[i],H()),W.nextNode(),o.push({type:2,index:++n});r.append(e[t],H())}}}else if(8===r.nodeType)if(r.data===M)o.push({type:2,index:n});else{let e=-1;for(;-1!==(e=r.data.indexOf(z,e+1));)o.push({type:7,index:n}),e+=z.length-1}n++}}static createElement(e,t){const i=E.createElement("template");return i.innerHTML=e,i}}function Q(e,t,i=e,r){if(t===q)return t;let n=void 0!==r?i._$Co?.[r]:i._$Cl;const a=D(t)?void 0:t._$litDirective$;return n?.constructor!==a&&(n?._$AO?.(!1),void 0===a?n=void 0:(n=new a(e),n._$AT(e,i,r)),void 0!==r?(i._$Co??=[])[r]=n:i._$Cl=n),void 0!==n&&(t=Q(e,n._$AS(e,t.values),n,r)),t}class ee{constructor(e,t){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){const{el:{content:t},parts:i}=this._$AD,r=(e?.creationScope??E).importNode(t,!0);W.currentNode=r;let n=W.nextNode(),a=0,s=0,o=i[0];for(;void 0!==o;){if(a===o.index){let t;2===o.type?t=new te(n,n.nextSibling,this,e):1===o.type?t=new o.ctor(n,o.name,o.strings,this,e):6===o.type&&(t=new se(n,this,e)),this._$AV.push(t),o=i[++s]}a!==o?.index&&(n=W.nextNode(),a++)}return W.currentNode=E,r}p(e){let t=0;for(const i of this._$AV)void 0!==i&&(void 0!==i.strings?(i._$AI(e,i,t),t+=i.strings.length-2):i._$AI(e[t])),t++}}class te{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,t,i,r){this.type=2,this._$AH=K,this._$AN=void 0,this._$AA=e,this._$AB=t,this._$AM=i,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode;const t=this._$AM;return void 0!==t&&11===e?.nodeType&&(e=t.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,t=this){e=Q(this,e,t),D(e)?e===K||null==e||""===e?(this._$AH!==K&&this._$AR(),this._$AH=K):e!==this._$AH&&e!==q&&this._(e):void 0!==e._$litType$?this.$(e):void 0!==e.nodeType?this.T(e):(e=>j(e)||"function"==typeof e?.[Symbol.iterator])(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==K&&D(this._$AH)?this._$AA.nextSibling.data=e:this.T(E.createTextNode(e)),this._$AH=e}$(e){const{values:t,_$litType$:i}=e,r="number"==typeof i?this._$AC(e):(void 0===i.el&&(i.el=J.createElement(Y(i.h,i.h[0]),this.options)),i);if(this._$AH?._$AD===r)this._$AH.p(t);else{const e=new ee(r,this),i=e.u(this.options);e.p(t),this.T(i),this._$AH=e}}_$AC(e){let t=G.get(e.strings);return void 0===t&&G.set(e.strings,t=new J(e)),t}k(e){j(this._$AH)||(this._$AH=[],this._$AR());const t=this._$AH;let i,r=0;for(const n of e)r===t.length?t.push(i=new te(this.O(H()),this.O(H()),this,this.options)):i=t[r],i._$AI(n),r++;r<t.length&&(this._$AR(i&&i._$AB.nextSibling,r),t.length=r)}_$AR(e=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);e!==this._$AB;){const t=k(e).nextSibling;k(e).remove(),e=t}}setConnected(e){void 0===this._$AM&&(this._$Cv=e,this._$AP?.(e))}}class ie{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,t,i,r,n){this.type=1,this._$AH=K,this._$AN=void 0,this.element=e,this.name=t,this._$AM=r,this.options=n,i.length>2||""!==i[0]||""!==i[1]?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=K}_$AI(e,t=this,i,r){const n=this.strings;let a=!1;if(void 0===n)e=Q(this,e,t,0),a=!D(e)||e!==this._$AH&&e!==q,a&&(this._$AH=e);else{const r=e;let s,o;for(e=n[0],s=0;s<n.length-1;s++)o=Q(this,r[i+s],t,s),o===q&&(o=this._$AH[s]),a||=!D(o)||o!==this._$AH[s],o===K?e=K:e!==K&&(e+=(o??"")+n[s+1]),this._$AH[s]=o}a&&!r&&this.j(e)}j(e){e===K?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}}class re extends ie{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===K?void 0:e}}class ne extends ie{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==K)}}class ae extends ie{constructor(e,t,i,r,n){super(e,t,i,r,n),this.type=5}_$AI(e,t=this){if((e=Q(this,e,t,0)??K)===q)return;const i=this._$AH,r=e===K&&i!==K||e.capture!==i.capture||e.once!==i.once||e.passive!==i.passive,n=e!==K&&(i===K||r);r&&this.element.removeEventListener(this.name,this,i),n&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){"function"==typeof this._$AH?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}}class se{constructor(e,t,i){this.element=e,this.type=6,this._$AN=void 0,this._$AM=t,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(e){Q(this,e)}}const oe=x.litHtmlPolyfillSupport;oe?.(J,te),(x.litHtmlVersions??=[]).push("3.3.3");const le=globalThis;class ce extends w{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){const t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=((e,t,i)=>{const r=i?.renderBefore??t;let n=r._$litPart$;if(void 0===n){const e=i?.renderBefore??null;r._$litPart$=n=new te(t.insertBefore(H(),e),e,void 0,i??{})}return n._$AI(e),n})(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return q}}ce._$litElement$=!0,ce.finalized=!0,le.litElementHydrateSupport?.({LitElement:ce});const de=le.litElementPolyfillSupport;de?.({LitElement:ce}),(le.litElementVersions??=[]).push("4.2.2");var pe="M13 14H11V9H13M13 18H11V16H13M1 21H23L12 2L1 21Z",ue="M11,4H13V16L18.5,10.5L19.92,11.92L12,19.84L4.08,11.92L5.5,10.5L11,16V4Z",he="M13,20H11V8L5.5,13.5L4.08,12.08L12,4.16L19.92,12.08L18.5,13.5L13,8V20Z",me="M12 5.69L17 10.19V18H15V12H9V18H7V10.19L12 5.69M12 3L2 12H5V20H11V14H13V20H19V12H22",ge="M8,5.14V19.14L19,12.14L8,5.14Z",_e="M19,6A1,1 0 0,0 20,5A1,1 0 0,0 19,4A1,1 0 0,0 18,5A1,1 0 0,0 19,6M19,2A3,3 0 0,1 22,5V11H18V7H6V11H2V5A3,3 0 0,1 5,2H19M18,18.25C18,18.63 17.79,18.96 17.47,19.13L12.57,21.82C12.4,21.94 12.21,22 12,22C11.79,22 11.59,21.94 11.43,21.82L6.53,19.13C6.21,18.96 6,18.63 6,18.25V13C6,12.62 6.21,12.29 6.53,12.12L11.43,9.68C11.59,9.56 11.79,9.5 12,9.5C12.21,9.5 12.4,9.56 12.57,9.68L17.47,12.12C17.79,12.29 18,12.62 18,13V18.25M12,11.65L9.04,13L12,14.6L14.96,13L12,11.65M8,17.66L11,19.29V16.33L8,14.71V17.66M16,17.66V14.71L13,16.33V19.29L16,17.66Z";function fe(e,t){if("undefined"!=typeof customElements&&!customElements.get(e))try{customElements.define(e,t)}catch{}}function be(e,t,i){e.dispatchEvent(new CustomEvent(t,{detail:i,bubbles:!0,composed:!0}))}function ve(e,t=!1){t?window.history.replaceState(null,"",e):window.history.pushState(null,"",e),be(window,"location-changed",{replace:t})}function ye(e="light"){be(window,"haptic",e)}const $e="anycubic_cloud";function we(e){if(!e?.devices||!e.entities)return[];const t=new Set;for(const i of Object.values(e.entities))i.platform===$e&&i.device_id&&t.add(i.device_id);return Object.values(e.devices).filter(e=>"Anycubic"===e.manufacturer&&!e.via_device_id&&t.has(e.id))}function xe(e){return e?.name_by_user||e?.name||void 0}function ke(e){const t=e.indexOf(".");return t<0?e:e.slice(t+1)}function Ae(e){const t=e.indexOf(".");return t<0?"":e.slice(0,t)}function Ce(e){if(0===e.length)return"";const t=e.map(ke);let i=t[0];for(const e of t.slice(1)){let t=0;for(;t<i.length&&t<e.length&&i[t]===e[t];)t++;if(i=i.slice(0,t),""===i)return""}const r=i.lastIndexOf("_");return r<0?"":i.slice(0,r+1)}function Se(e){return null==e||""===e||"unknown"===e||"unavailable"===e}class ze{constructor(e,t){this.hass=e,this.deviceId=t,this.cache=new Map,this.set=function(e,t){const i=t?e?.devices?.[t]:void 0;if(!e||!i)return{device:i,deviceIds:[],entityIds:[],prefix:""};const r=[i.id,...Object.values(e.devices).filter(e=>e.via_device_id===i.id).map(e=>e.id)],n=new Set(r),a=Object.values(e.entities??{}).filter(e=>e.device_id&&n.has(e.device_id)).map(e=>e.entity_id);return{device:i,deviceIds:r,entityIds:a,prefix:Ce(a)}}(e,t)}get device(){return this.set.device}get exists(){return void 0!==this.set.device}get name(){return xe(this.set.device)}get configEntry(){const e=this.set.device;return e?.primary_config_entry??e?.config_entries?.[0]??void 0}id(e,t="sensor"){const i=`${t}|${e}`;return this.cache.has(i)||this.cache.set(i,function(e,t,i,r){if(!e)return;const n=t.entityIds.filter(t=>Ae(t)===r&&void 0!==e.states?.[t]),a=e=>e.length<=1?e[0]:(t.prefix?e.find(e=>ke(e).startsWith(t.prefix)):void 0)??e[0],s=e.entities??{},o=n.filter(e=>s[e]?.translation_key===i);if(o.length)return a(o);const l=n.filter(e=>{const t=s[e]?.translation_key,r=ke(e);return null==t&&(r===i||r.endsWith(`_${i}`))});if(l.length>1&&t.prefix){const e=l.find(e=>ke(e)===`${t.prefix}${i}`);if(e)return e}return a(l)}(this.hass,this.set,e,t)),this.cache.get(i)}entity(e,t="sensor"){const i=this.id(e,t);return i?this.hass?.states?.[i]:void 0}value(e,t="sensor"){const i=this.entity(e,t)?.state;return Se(i)?void 0:i}num(e,t="sensor"){const i=this.value(e,t);if(void 0===i)return;const r=Number(i);return Number.isFinite(r)?r:void 0}isOn(e,t="binary_sensor"){const i=this.value(e,t);return"on"===i||"off"!==i&&void 0}attr(e,t,i="sensor"){return this.entity(e,i)?.attributes?.[t]}usable(e,t){const i=this.entity(e,t)?.state;return void 0!==i&&"unavailable"!==i}get materialType(){return this.attr("current_status","material_type")}get isResin(){return"Resin"===this.materialType}get isFilament(){return"Filament"===this.materialType}aceActive(e){return"active"===this.value(0===e?"ace_spools":"secondary_ace_spools")}camera(e){return function(e,t,i){if(!e)return;const r=t.entityIds.filter(e=>"camera"===Ae(e)).map(t=>{const i=e.entities?.[t]?.translation_key,r=i?"cloud_camera"===i:ke(t).endsWith("cloud_camera"),n=e.states?.[t]?.state;return{entityId:t,isCloud:r,available:void 0!==n&&"unavailable"!==n}});if(r.sort((e,t)=>Number(e.isCloud)-Number(t.isCloud)),i){const e=r.find(e=>e.entityId===i);return e??{entityId:i,isCloud:ke(i).endsWith("cloud_camera"),available:!0}}return r.find(e=>e.available)??r[0]}(this.hass,this.set,e)}}function Me(e){return{language:e?.locale?.language||e?.language||void 0,number_format:e?.locale?.number_format}}function Le(e){return"string"==typeof e?{language:e}:e??{}}const Ee=new Map;function He(e,t){const i=Le(e),r=function(e){const t=Le(e);switch(t.number_format){case"system":return;case"comma_decimal":case"none":return["en-US","en"];case"decimal_comma":return["de","es","it"];case"space_comma":return["fr","sv","cs"];case"quote_decimal":return["de-CH"];default:return t.language||"en"}}(i),n="none"===i.number_format?{...t,useGrouping:!1}:t,a=JSON.stringify([r??null,n]);let s=Ee.get(a);if(!s){try{s=new Intl.NumberFormat(r,n)}catch{s=new Intl.NumberFormat("en",n)}Ee.set(a,s)}return s}function De(e,t,i=0,r=i){if(!Number.isFinite(e))return String(e);const n=Math.min(20,Math.max(0,Math.trunc(i))),a=Math.min(n,Math.max(0,Math.trunc(r))),s=Number(e.toFixed(n))||0;return He(t,{minimumFractionDigits:a,maximumFractionDigits:n}).format(s)}function je(e,t){const i=String(e),r=function(e){const t=/^[-+]?\d+(?:\.(\d+))?$/.exec(e.trim());return t?t[1]?.length??0:void 0}(i);return void 0===r||r>20?i:De(Number(i),t,r)}const Ve="—";function Pe(e,t,i){if(void 0===e||!Number.isFinite(e))return Ve;let r=Math.max(0,e);r=t?60*Math.ceil(r/60):Math.floor(r);const n=Math.floor(r/86400),a=Math.floor(r%86400/3600),s=Math.floor(r%3600/60),o=r%60,l=e=>De(e,i),c=(e,t,i,r)=>i>0?`${l(e)}${t} ${l(i)}${r}`:`${l(e)}${t}`;return n>0?c(n,"d",a,"h"):a>0?c(a,"h",s,"m"):t?`${l(s)}m`:s>0?c(s,"m",o,"s"):`${l(o)}s`}function Te(e,t,i,r,n=new Date){const a=function(e,t,i){if(!e||Number.isNaN(e.getTime()))return Ve;const r=e=>String(e).padStart(2,"0"),n=i?"":`:${r(e.getSeconds())}`,a=r(e.getMinutes());if(t)return`${r(e.getHours())}:${a}${n}`;const s=e.getHours();return`${s%12==0?12:s%12}:${a}${n} ${s<12?"am":"pm"}`}(e,t,i);if(!e||a===Ve)return a;if(e.getFullYear()===n.getFullYear()&&e.getMonth()===n.getMonth()&&e.getDate()===n.getDate())return a;let s;try{s=new Intl.DateTimeFormat(r||"en",{weekday:"short"}).format(e)}catch{s=new Intl.DateTimeFormat("en",{weekday:"short"}).format(e)}return`${s} ${a}`}function Ie(e,t,i){return void 0!==e&&Number.isFinite(e)?function(e,t,i){if(!i)return De(e,t,2);try{return He(t,{style:"currency",currency:i}).format(e||0)}catch{return`${De(e,t,2)} ${i}`}}(e,t,i):Ve}function Be(e,t,i){return void 0!==e&&Number.isFinite(e)?`${De(e,i,t)}%`:Ve}function Ne(e){return Math.min(100,Math.max(0,e))}const Oe={en:{title:"Anycubic printers",common:{actions:{cancel:"cancel",pause:"pause",print:"Print",resume:"resume",yes:"Yes",no:"No",save:"Save",close:"Close",delete:"Delete",refresh:"Refresh"},messages:{refresh_unavailable:"This list can't be fetched over the current connection, so refreshing is switched off.",no_printer:"No printer selected",page_not_found:"There's nothing at this address.",unknown:"Unknown"},states:{printing:"Printing",paused:"Paused",finished:"Finished",failed:"Failed",cancelled:"Cancelled",downloading:"Downloading",checking:"Checking",preheating:"Preheating",slicing:"Slicing",levelling:"Levelling",idle:"Idle",unknown:"Unknown",offline:"Offline",moving:"Moving",busy:"Busy",available:"Ready",operational:"Ready",free:"Ready"},values:{online:"Online",offline:"Offline",drying:"Drying",not_drying:"Not drying",available:"Available",busy:"Busy",update_available:"Update ready",up_to_date:"Current",minutes:"min",layers:"layers"}},card:{fallback_name:"3D printer",buttons:{print_settings:"Print settings",dry:"Dry",runout_refill:"Auto refill",toggle_body:"Show or hide details",light:"Printer light",power:"Printer power"},controls:{pause:"Pause",resume:"Resume",cancel:"Cancel",confirm_cancel:"Stop this print? It can't be resumed afterwards."},progress:{layer:"Layer {current} of {total}"},media_view:{tabs:{camera:"Camera",preview:"Job render",printer:"Printer",printer_model:"Printer with model"},live:"LIVE",preview_alt:"Render of the current job",camera_unavailable:"The camera isn't available right now.",player_unavailable:"The video player couldn't be loaded.",starting:"Starting video…"},move:{title:"Move axes",step:"Step",home_all:"Home every axis",home_xy:"Home X/Y",home_z:"Home Z",motors_off:"Release motors",x_plus:"X+",x_minus:"X−",y_plus:"Y+",y_minus:"Y−",z_plus:"Z up",z_minus:"Z down",moving:"Moving…",failed:"The printer refused that move. Home the Z axis on its own first, then try again."},sections:{filament:"Filament",insights:"Usage and cost"},insights:{job_cost:"This print",last_job_cost:"Previous print",filament_cost_total:"Spent on filament",job_filament_required:"Print needs",job_filament_shortfall:"Missing",nozzle_wear_percent:"Nozzle wear",spool_inventory_remaining:"Left on spools",insufficient:"The loaded spools may not hold enough filament for this print.",empty:"Figures show up here after a print finishes and spool weights have been entered."},monitored_stats:{ETA:"Done at",Elapsed:"Time spent",Remaining:"Time left",Status:"State",Online:"Connection",Availability:"Printer",Project:"File",Layer:"Layer",Hotend:"Nozzle",Bed:"Bed","T Hotend":"Nozzle target","T Bed":"Bed target","Dry Status":"Dryer","Dry Time":"Drying left","Speed Mode":"Speed","Fan Speed":"Part fan","On Time":"Exposure","Off Time":"Rest time","Bottom Time":"Base exposure","Model Height":"Model height","Bottom Layers":"Base layers","Z Up Height":"Lift height","Z Up Speed":"Lift speed","Z Down Speed":"Lower speed"},print_settings:{heading:"Print settings",confirm_heading:"Are you sure?",confirm_message:"Do you want to {action} the print?",label_speed_mode:"Speed",label_nozzle_temp:"Nozzle target (°C)",label_hotbed_temp:"Bed target (°C)",label_fan_speed:"Part fan (%)",label_aux_fan_speed:"Side fan (%)",label_box_fan_speed:"Enclosure fan",print_pause:"Pause",print_resume:"Resume",print_cancel:"Cancel print",save_speed_mode:"Apply speed",save_target_nozzle:"Apply nozzle",save_target_hotbed:"Apply bed",save_fan_speed:"Apply fan",save_aux_fan_speed:"Apply side fan",save_box_fan_speed:"Apply enclosure fan"},drying_settings:{heading:"Filament dryer",button_preset:"Preset {number}",button_stop_drying:"Stop drying",button_minutes:"min"},spool_settings:{heading:"Slot {slot}",label_select_material:"Material",label_select_colour:"Colour",label_preset_colours:"Saved colours",placeholder_material:"Choose…"},configure:{tabs:{main:"General",stats:"Rows",colours:"Colours"},labels:{printer_id:"Printer",vertical:"Stack the picture above the details",round:"Round numbers",use_24hr:"24-hour clock",show_settings_button:"Always offer print settings",always_show:"Keep details open when idle",temperature_unit:"Temperature unit",light_entity_id:"Light",power_entity_id:"Power switch",camera_entity_id:"Camera",scale_factor:"Picture width",slot_colors:"Colour shortcuts",media_view:"Picture shown first",printer_art:"Printer drawing",show_controls:"Show print buttons",show_move_buttons:"Show axis controls",sections:"Extra sections",no_camera:"Never start a camera",monitored_stats:"Pick the rows to show and put them in order",add_colour:"Add colour",remove:"Remove",move_up:"Up",move_down:"Down"},helpers:{light_entity_id:"Any light you want to switch from the card header.",power_entity_id:"A smart plug or other switch that powers the printer. Leave empty if you have none.",camera_entity_id:"Leave empty to let the card pick the printer's camera."},options:{printer_art:{auto:"Match my printer",kobra_s1:"Enclosed",kobra_s1_combo:"Enclosed with ACE",kobra_3:"Open frame",resin:"Resin",fdm:"Simple"},media_view:{auto:"Automatic",camera:"Camera",preview:"Job render",printer:"Printer drawing",printer_model:"Drawing with model",none:"Nothing"},sections:{filament:"Filament",insights:"Usage and cost"},scale_factor:{1:"Same width as the details",.75:"Slightly narrower",.5:"Half the details' width"}}}},panels:{initial:{printer_select:"Which printer would you like to open?",no_printers:"No printers from this integration were found."},main:{title:"Overview",cards:{main:{description:"Printer details",fields:{printer_name:"Name",printer_id:"Printer ID",printer_mac:"MAC address",printer_model:"Model",printer_fw_version:"Firmware",printer_fw_update_available:"Firmware update",printer_online:"Connection",printer_available:"State",curr_nozzle_temp:"Nozzle",curr_hotbed_temp:"Bed",target_nozzle_temp:"Nozzle target",target_hotbed_temp:"Bed target",job_state:"Job",job_progress:"Progress",ace_fw_version:"ACE firmware",ace_fw_update_available:"ACE update",drying_active:"Dryer",drying_progress:"Drying left"}}},groups:{machine:"Machine",ace:"ACE",diagnostics:"Diagnostics"},presets:{title:"Card ideas",lede:"Copy one of these into a dashboard card's code editor.",full:"Everything",model:"With model",compact:"Small",vertical:"Tall",copy:"Copy",copied:"Copied"}},files_local:{title:"Printer storage",cards:{}},files_udisk:{title:"USB stick",cards:{}},files_cloud:{title:"Cloud files",cards:{}},print_no_cloud_save:{title:"Print a file",cards:{}},print_save_in_cloud:{title:"Print and keep in cloud",cards:{}},debug:{title:"Debug",cards:{}},files:{empty:"No files listed. Refresh to ask the printer.",confirm_delete:"Delete {name}? This can't be undone."},print:{file:"Sliced file",slots:"ACE slots, one per colour in the file (for example 1, 2)",slots_invalid:"Slots must be whole numbers separated by commas.",no_file:"Choose a file first.",uploading:"Uploading…",started:"Sent to the printer."}}},de:{title:"Anycubic-Drucker",common:{actions:{cancel:"abbrechen",pause:"pausieren",print:"Drucken",resume:"fortsetzen",yes:"Ja",no:"Nein",save:"Speichern",close:"Schließen",delete:"Löschen",refresh:"Aktualisieren"},messages:{refresh_unavailable:"Diese Liste kann über die aktuelle Verbindung nicht abgerufen werden, daher ist das Aktualisieren ausgeschaltet.",no_printer:"Kein Drucker ausgewählt",page_not_found:"Unter dieser Adresse gibt es nichts.",unknown:"Unbekannt"},states:{printing:"Wird gedruckt",paused:"Pausiert",finished:"Fertig",failed:"Fehlgeschlagen",cancelled:"Abgebrochen",downloading:"Wird heruntergeladen",checking:"Wird geprüft",preheating:"Wird vorgeheizt",slicing:"Wird geslict",levelling:"Wird nivelliert",idle:"Leerlauf",unknown:"Unbekannt",offline:"Offline",moving:"In Bewegung",busy:"Beschäftigt",available:"Bereit",operational:"Bereit",free:"Bereit"},values:{online:"Online",offline:"Offline",drying:"Trocknet",not_drying:"Trocknet nicht",available:"Verfügbar",busy:"Beschäftigt",update_available:"Update verfügbar",up_to_date:"Aktuell",minutes:"min",layers:"Schichten"}},card:{fallback_name:"3D-Drucker",buttons:{print_settings:"Druckeinstellungen",dry:"Trocknen",runout_refill:"Automatisches Nachladen",toggle_body:"Details ein- oder ausblenden",light:"Druckerbeleuchtung",power:"Stromversorgung des Druckers"},controls:{pause:"Pausieren",resume:"Fortsetzen",cancel:"Abbrechen",confirm_cancel:"Diesen Druck abbrechen? Er kann danach nicht fortgesetzt werden."},progress:{layer:"Schicht {current} von {total}"},media_view:{tabs:{camera:"Kamera",preview:"Druckvorschau",printer:"Drucker",printer_model:"Drucker mit Modell"},live:"LIVE",preview_alt:"Vorschaubild des aktuellen Drucks",camera_unavailable:"Die Kamera ist gerade nicht verfügbar.",player_unavailable:"Der Videoplayer konnte nicht geladen werden.",starting:"Video wird gestartet…"},move:{title:"Achsen bewegen",step:"Schrittweite",home_all:"Alle Achsen referenzieren",home_xy:"X/Y referenzieren",home_z:"Z referenzieren",motors_off:"Motoren freigeben",x_plus:"X+",x_minus:"X−",y_plus:"Y+",y_minus:"Y−",z_plus:"Z hoch",z_minus:"Z runter",moving:"Bewegt sich…",failed:"Der Drucker hat diese Bewegung abgelehnt. Referenziere zuerst die Z-Achse allein und versuche es dann erneut."},sections:{filament:"Filament",insights:"Verbrauch und Kosten"},insights:{job_cost:"Dieser Druck",last_job_cost:"Letzter Druck",filament_cost_total:"Für Filament ausgegeben",job_filament_required:"Bedarf des Drucks",job_filament_shortfall:"Fehlt",nozzle_wear_percent:"Düsenverschleiß",spool_inventory_remaining:"Rest auf Spulen",insufficient:"Die geladenen Spulen reichen für diesen Druck vielleicht nicht aus.",empty:"Werte erscheinen hier, sobald ein Druck fertig ist und Spulengewichte eingetragen sind."},monitored_stats:{ETA:"Fertig um",Elapsed:"Verstrichene Zeit",Remaining:"Restzeit",Status:"Status",Online:"Verbindung",Availability:"Drucker",Project:"Datei",Layer:"Schicht",Hotend:"Düse",Bed:"Heizbett","T Hotend":"Düse (Soll)","T Bed":"Heizbett (Soll)","Dry Status":"Trocknung","Dry Time":"Restliche Trocknungszeit","Speed Mode":"Geschwindigkeit","Fan Speed":"Bauteillüfter","On Time":"Belichtungszeit","Off Time":"Belichtungspause","Bottom Time":"Bodenbelichtungszeit","Model Height":"Modellhöhe","Bottom Layers":"Bodenschichten","Z Up Height":"Hubhöhe","Z Up Speed":"Hubgeschwindigkeit","Z Down Speed":"Absenkgeschwindigkeit"},print_settings:{heading:"Druckeinstellungen",confirm_heading:"Bist du sicher?",confirm_message:"Möchtest du den Druck {action}?",label_speed_mode:"Geschwindigkeit",label_nozzle_temp:"Düsen-Soll-Temperatur (°C)",label_hotbed_temp:"Heizbett-Soll-Temperatur (°C)",label_fan_speed:"Bauteillüfter (%)",label_aux_fan_speed:"Zusatzlüfter (%)",label_box_fan_speed:"Bauraumlüfter",print_pause:"Pausieren",print_resume:"Fortsetzen",print_cancel:"Druck abbrechen",save_speed_mode:"Geschwindigkeit übernehmen",save_target_nozzle:"Düse übernehmen",save_target_hotbed:"Heizbett übernehmen",save_fan_speed:"Lüfter übernehmen",save_aux_fan_speed:"Zusatzlüfter übernehmen",save_box_fan_speed:"Bauraumlüfter übernehmen"},drying_settings:{heading:"Filamenttrocknung",button_preset:"Voreinstellung {number}",button_stop_drying:"Trocknung stoppen",button_minutes:"min"},spool_settings:{heading:"Slot {slot}",label_select_material:"Material",label_select_colour:"Farbe",label_preset_colours:"Gespeicherte Farben",placeholder_material:"Auswählen…"},configure:{tabs:{main:"Allgemein",stats:"Zeilen",colours:"Farben"},labels:{printer_id:"Drucker",vertical:"Bild über den Details anordnen",round:"Zahlen runden",use_24hr:"24-Stunden-Uhr",show_settings_button:"Druckeinstellungen immer anbieten",always_show:"Details im Leerlauf geöffnet lassen",temperature_unit:"Temperatureinheit",light_entity_id:"Licht",power_entity_id:"Netzschalter",camera_entity_id:"Kamera",scale_factor:"Bildbreite",slot_colors:"Farbschnellwahl",media_view:"Zuerst gezeigtes Bild",printer_art:"Druckerzeichnung",show_controls:"Druckknöpfe anzeigen",show_move_buttons:"Achsensteuerung anzeigen",sections:"Zusätzliche Abschnitte",no_camera:"Nie eine Kamera starten",monitored_stats:"Wähle die anzuzeigenden Zeilen und ordne sie",add_colour:"Farbe hinzufügen",remove:"Entfernen",move_up:"Nach oben",move_down:"Nach unten"},helpers:{light_entity_id:"Ein beliebiges Licht, das du über die Kopfzeile der Karte schalten möchtest.",power_entity_id:"Eine smarte Steckdose oder ein anderer Schalter, der den Drucker mit Strom versorgt. Leer lassen, wenn du keinen hast.",camera_entity_id:"Leer lassen, damit die Karte die Kamera des Druckers wählt."},options:{printer_art:{auto:"Passend zu meinem Drucker",kobra_s1:"Geschlossen",kobra_s1_combo:"Geschlossen mit ACE",kobra_3:"Offener Rahmen",resin:"Harz",fdm:"Einfach"},media_view:{auto:"Automatisch",camera:"Kamera",preview:"Druckvorschau",printer:"Druckerzeichnung",printer_model:"Zeichnung mit Modell",none:"Nichts"},sections:{filament:"Filament",insights:"Verbrauch und Kosten"},scale_factor:{1:"So breit wie die Details",.75:"Etwas schmaler",.5:"Halb so breit wie die Details"}}}},panels:{initial:{printer_select:"Welchen Drucker möchtest du öffnen?",no_printers:"Es wurden keine Drucker dieser Integration gefunden."},main:{title:"Übersicht",cards:{main:{description:"Druckerdetails",fields:{printer_name:"Name",printer_id:"Drucker-ID",printer_mac:"MAC-Adresse",printer_model:"Modell",printer_fw_version:"Firmware",printer_fw_update_available:"Firmware-Update",printer_online:"Verbindung",printer_available:"Status",curr_nozzle_temp:"Düse",curr_hotbed_temp:"Heizbett",target_nozzle_temp:"Düse (Soll)",target_hotbed_temp:"Heizbett (Soll)",job_state:"Druckauftrag",job_progress:"Fortschritt",ace_fw_version:"ACE-Firmware",ace_fw_update_available:"ACE-Update",drying_active:"Trocknung",drying_progress:"Restliche Trocknungszeit"}}},groups:{machine:"Gerät",ace:"ACE",diagnostics:"Diagnose"},presets:{title:"Kartenideen",lede:"Kopiere eine davon in den Code-Editor einer Dashboard-Karte.",full:"Alles",model:"Mit Modell",compact:"Klein",vertical:"Hoch",copy:"Kopieren",copied:"Kopiert"}},files_local:{title:"Druckerspeicher",cards:{}},files_udisk:{title:"USB-Stick",cards:{}},files_cloud:{title:"Cloud-Dateien",cards:{}},print_no_cloud_save:{title:"Datei drucken",cards:{}},print_save_in_cloud:{title:"Drucken und in der Cloud behalten",cards:{}},debug:{title:"Debug",cards:{}},files:{empty:"Keine Dateien aufgelistet. Aktualisiere, um den Drucker zu fragen.",confirm_delete:"{name} löschen? Das kann nicht rückgängig gemacht werden."},print:{file:"Geslicte Datei",slots:"ACE-Slots, einer pro Farbe der Datei (zum Beispiel 1, 2)",slots_invalid:"Slots müssen ganze Zahlen sein, durch Kommas getrennt.",no_file:"Wähle zuerst eine Datei.",uploading:"Wird hochgeladen…",started:"An den Drucker gesendet."}}},es:{title:"Impresoras Anycubic",common:{actions:{cancel:"cancelar",pause:"pausar",print:"Imprimir",resume:"reanudar",yes:"Sí",no:"No",save:"Guardar",close:"Cerrar",delete:"Eliminar",refresh:"Actualizar"},messages:{refresh_unavailable:"Esta lista no se puede obtener con la conexión actual, así que la actualización está desactivada.",no_printer:"No hay ninguna impresora seleccionada",page_not_found:"No hay nada en esta dirección.",unknown:"Desconocido"},states:{printing:"Imprimiendo",paused:"En pausa",finished:"Finalizado",failed:"Fallido",cancelled:"Cancelado",downloading:"Descargando",checking:"Comprobando",preheating:"Precalentando",slicing:"Laminando",levelling:"Nivelando",idle:"Inactivo",unknown:"Desconocido",offline:"Sin conexión",moving:"En movimiento",busy:"Ocupada",available:"Preparada",operational:"Preparada",free:"Preparada"},values:{online:"En línea",offline:"Sin conexión",drying:"Secando",not_drying:"Sin secado",available:"Disponible",busy:"Ocupada",update_available:"Actualización disponible",up_to_date:"Actualizado",minutes:"min",layers:"capas"}},card:{fallback_name:"Impresora 3D",buttons:{print_settings:"Ajustes de impresión",dry:"Secar",runout_refill:"Recarga automática",toggle_body:"Mostrar u ocultar detalles",light:"Luz de la impresora",power:"Alimentación de la impresora"},controls:{pause:"Pausar",resume:"Reanudar",cancel:"Cancelar",confirm_cancel:"¿Detener esta impresión? Después no se podrá reanudar."},progress:{layer:"Capa {current} de {total}"},media_view:{tabs:{camera:"Cámara",preview:"Vista previa",printer:"Impresora",printer_model:"Impresora con modelo"},live:"EN DIRECTO",preview_alt:"Vista previa de la impresión actual",camera_unavailable:"La cámara no está disponible en este momento.",player_unavailable:"No se pudo cargar el reproductor de vídeo.",starting:"Iniciando el vídeo…"},move:{title:"Mover los ejes",step:"Paso",home_all:"Llevar todos los ejes al origen",home_xy:"Llevar X/Y al origen",home_z:"Llevar Z al origen",motors_off:"Liberar motores",x_plus:"X+",x_minus:"X−",y_plus:"Y+",y_minus:"Y−",z_plus:"Subir Z",z_minus:"Bajar Z",moving:"Moviendo…",failed:"La impresora ha rechazado ese movimiento. Lleva primero solo el eje Z al origen y vuelve a intentarlo."},sections:{filament:"Filamento",insights:"Consumo y coste"},insights:{job_cost:"Esta impresión",last_job_cost:"Impresión anterior",filament_cost_total:"Gastado en filamento",job_filament_required:"Necesario para la impresión",job_filament_shortfall:"Falta",nozzle_wear_percent:"Desgaste de la boquilla",spool_inventory_remaining:"Restante en bobinas",insufficient:"Puede que las bobinas cargadas no tengan suficiente filamento para esta impresión.",empty:"Las cifras aparecen aquí cuando termina una impresión y se han introducido los pesos de las bobinas."},monitored_stats:{ETA:"Fin estimado",Elapsed:"Tiempo transcurrido",Remaining:"Tiempo restante",Status:"Estado",Online:"Conexión",Availability:"Impresora",Project:"Archivo",Layer:"Capa",Hotend:"Boquilla",Bed:"Cama","T Hotend":"Boquilla (deseada)","T Bed":"Cama (deseada)","Dry Status":"Secado","Dry Time":"Secado restante","Speed Mode":"Velocidad","Fan Speed":"Ventilador de capa","On Time":"Exposición","Off Time":"Tiempo de luz apagada","Bottom Time":"Exposición de capas base","Model Height":"Altura del modelo","Bottom Layers":"Capas base","Z Up Height":"Altura de elevación","Z Up Speed":"Velocidad de elevación","Z Down Speed":"Velocidad de bajada"},print_settings:{heading:"Ajustes de impresión",confirm_heading:"¿Estás seguro?",confirm_message:"¿Quieres {action} la impresión?",label_speed_mode:"Velocidad",label_nozzle_temp:"Temperatura deseada de la boquilla (°C)",label_hotbed_temp:"Temperatura deseada de la cama (°C)",label_fan_speed:"Ventilador de capa (%)",label_aux_fan_speed:"Ventilador auxiliar (%)",label_box_fan_speed:"Ventilador de la cámara",print_pause:"Pausar",print_resume:"Reanudar",print_cancel:"Cancelar la impresión",save_speed_mode:"Aplicar velocidad",save_target_nozzle:"Aplicar boquilla",save_target_hotbed:"Aplicar cama",save_fan_speed:"Aplicar ventilador",save_aux_fan_speed:"Aplicar ventilador auxiliar",save_box_fan_speed:"Aplicar ventilador de la cámara"},drying_settings:{heading:"Secado de filamento",button_preset:"Preajuste {number}",button_stop_drying:"Detener secado",button_minutes:"min"},spool_settings:{heading:"Ranura {slot}",label_select_material:"Material",label_select_colour:"Color",label_preset_colours:"Colores guardados",placeholder_material:"Elige…"},configure:{tabs:{main:"General",stats:"Filas",colours:"Colores"},labels:{printer_id:"Impresora",vertical:"Colocar la imagen encima de los detalles",round:"Redondear los números",use_24hr:"Reloj de 24 horas",show_settings_button:"Ofrecer siempre los ajustes de impresión",always_show:"Mantener los detalles abiertos en reposo",temperature_unit:"Unidad de temperatura",light_entity_id:"Luz",power_entity_id:"Interruptor de alimentación",camera_entity_id:"Cámara",scale_factor:"Ancho de la imagen",slot_colors:"Accesos rápidos de color",media_view:"Imagen que se muestra primero",printer_art:"Dibujo de la impresora",show_controls:"Mostrar los botones de impresión",show_move_buttons:"Mostrar los controles de ejes",sections:"Secciones adicionales",no_camera:"No iniciar nunca una cámara",monitored_stats:"Elige las filas que se muestran y ordénalas",add_colour:"Añadir color",remove:"Quitar",move_up:"Subir",move_down:"Bajar"},helpers:{light_entity_id:"Cualquier luz que quieras encender o apagar desde la cabecera de la tarjeta.",power_entity_id:"Un enchufe inteligente u otro interruptor que alimenta la impresora. Déjalo vacío si no tienes ninguno.",camera_entity_id:"Déjalo vacío para que la tarjeta elija la cámara de la impresora."},options:{printer_art:{auto:"Según mi impresora",kobra_s1:"Cerrada",kobra_s1_combo:"Cerrada con ACE",kobra_3:"Marco abierto",resin:"Resina",fdm:"Sencilla"},media_view:{auto:"Automático",camera:"Cámara",preview:"Vista previa",printer:"Dibujo de la impresora",printer_model:"Dibujo con modelo",none:"Nada"},sections:{filament:"Filamento",insights:"Consumo y coste"},scale_factor:{1:"Mismo ancho que los detalles",.75:"Algo más estrecha",.5:"La mitad del ancho de los detalles"}}}},panels:{initial:{printer_select:"¿Qué impresora quieres abrir?",no_printers:"No se encontró ninguna impresora de esta integración."},main:{title:"Resumen",cards:{main:{description:"Detalles de la impresora",fields:{printer_name:"Nombre",printer_id:"ID de la impresora",printer_mac:"Dirección MAC",printer_model:"Modelo",printer_fw_version:"Firmware",printer_fw_update_available:"Actualización de firmware",printer_online:"Conexión",printer_available:"Estado",curr_nozzle_temp:"Boquilla",curr_hotbed_temp:"Cama",target_nozzle_temp:"Boquilla (deseada)",target_hotbed_temp:"Cama (deseada)",job_state:"Trabajo",job_progress:"Progreso",ace_fw_version:"Firmware del ACE",ace_fw_update_available:"Actualización del ACE",drying_active:"Secado",drying_progress:"Secado restante"}}},groups:{machine:"Máquina",ace:"ACE",diagnostics:"Diagnóstico"},presets:{title:"Ideas de tarjetas",lede:"Copia una de ellas en el editor de código de una tarjeta del panel de control.",full:"Todo",model:"Con modelo",compact:"Pequeña",vertical:"Alta",copy:"Copiar",copied:"Copiado"}},files_local:{title:"Almacenamiento de la impresora",cards:{}},files_udisk:{title:"Memoria USB",cards:{}},files_cloud:{title:"Archivos en la nube",cards:{}},print_no_cloud_save:{title:"Imprimir un archivo",cards:{}},print_save_in_cloud:{title:"Imprimir y guardar en la nube",cards:{}},debug:{title:"Depuración",cards:{}},files:{empty:"No hay archivos en la lista. Actualiza para preguntar a la impresora.",confirm_delete:"¿Eliminar {name}? Esto no se puede deshacer."},print:{file:"Archivo laminado",slots:"Ranuras del ACE, una por cada color del archivo (por ejemplo 1, 2)",slots_invalid:"Las ranuras deben ser números enteros separados por comas.",no_file:"Elige primero un archivo.",uploading:"Subiendo…",started:"Enviado a la impresora."}}},fr:{title:"Imprimantes Anycubic",common:{actions:{cancel:"annuler",pause:"mettre en pause",print:"Imprimer",resume:"reprendre",yes:"Oui",no:"Non",save:"Enregistrer",close:"Fermer",delete:"Supprimer",refresh:"Actualiser"},messages:{refresh_unavailable:"Cette liste ne peut pas être récupérée avec la connexion actuelle, l'actualisation est donc désactivée.",no_printer:"Aucune imprimante sélectionnée",page_not_found:"Il n'y a rien à cette adresse.",unknown:"Inconnu"},states:{printing:"Impression",paused:"En pause",finished:"Terminée",failed:"Échouée",cancelled:"Annulée",downloading:"Téléchargement",checking:"Vérification",preheating:"Préchauffage",slicing:"Tranchage",levelling:"Nivellement",idle:"Inactive",unknown:"Inconnu",offline:"Hors ligne",moving:"En mouvement",busy:"Occupée",available:"Prête",operational:"Prête",free:"Prête"},values:{online:"En ligne",offline:"Hors ligne",drying:"Séchage en cours",not_drying:"Pas de séchage",available:"Disponible",busy:"Occupée",update_available:"Mise à jour disponible",up_to_date:"À jour",minutes:"min",layers:"couches"}},card:{fallback_name:"Imprimante 3D",buttons:{print_settings:"Paramètres d'impression",dry:"Sécher",runout_refill:"Recharge automatique",toggle_body:"Afficher ou masquer les détails",light:"Éclairage de l'imprimante",power:"Alimentation de l'imprimante"},controls:{pause:"Pause",resume:"Reprendre",cancel:"Annuler",confirm_cancel:"Arrêter cette impression ? Elle ne pourra pas être reprise ensuite."},progress:{layer:"Couche {current} sur {total}"},media_view:{tabs:{camera:"Caméra",preview:"Aperçu",printer:"Imprimante",printer_model:"Imprimante avec modèle"},live:"EN DIRECT",preview_alt:"Aperçu de l'impression en cours",camera_unavailable:"La caméra n'est pas disponible pour le moment.",player_unavailable:"Le lecteur vidéo n'a pas pu être chargé.",starting:"Démarrage de la vidéo…"},move:{title:"Déplacer les axes",step:"Pas",home_all:"Mettre tous les axes à l'origine",home_xy:"Mettre X/Y à l'origine",home_z:"Mettre Z à l'origine",motors_off:"Libérer les moteurs",x_plus:"X+",x_minus:"X−",y_plus:"Y+",y_minus:"Y−",z_plus:"Monter Z",z_minus:"Descendre Z",moving:"Déplacement…",failed:"L'imprimante a refusé ce déplacement. Mettez d'abord l'axe Z seul à l'origine, puis réessayez."},sections:{filament:"Filament",insights:"Consommation et coût"},insights:{job_cost:"Cette impression",last_job_cost:"Impression précédente",filament_cost_total:"Dépensé en filament",job_filament_required:"Nécessaire à l'impression",job_filament_shortfall:"Manquant",nozzle_wear_percent:"Usure de la buse",spool_inventory_remaining:"Reste sur les bobines",insufficient:"Les bobines chargées n'ont peut-être pas assez de filament pour cette impression.",empty:"Les chiffres apparaissent ici une fois qu'une impression est terminée et que les poids des bobines ont été saisis."},monitored_stats:{ETA:"Fin prévue",Elapsed:"Temps écoulé",Remaining:"Temps restant",Status:"État",Online:"Connexion",Availability:"Imprimante",Project:"Fichier",Layer:"Couche",Hotend:"Buse",Bed:"Plateau","T Hotend":"Buse (cible)","T Bed":"Plateau (cible)","Dry Status":"Séchage","Dry Time":"Séchage restant","Speed Mode":"Vitesse","Fan Speed":"Ventilateur de pièce","On Time":"Exposition","Off Time":"Temps lumière éteinte","Bottom Time":"Exposition des couches de base","Model Height":"Hauteur du modèle","Bottom Layers":"Couches de base","Z Up Height":"Hauteur de levée","Z Up Speed":"Vitesse de levée","Z Down Speed":"Vitesse de descente"},print_settings:{heading:"Paramètres d'impression",confirm_heading:"Êtes-vous sûr ?",confirm_message:"Voulez-vous {action} l'impression ?",label_speed_mode:"Vitesse",label_nozzle_temp:"Température cible de la buse (°C)",label_hotbed_temp:"Température cible du plateau (°C)",label_fan_speed:"Ventilateur de pièce (%)",label_aux_fan_speed:"Ventilateur auxiliaire (%)",label_box_fan_speed:"Ventilateur du caisson",print_pause:"Pause",print_resume:"Reprendre",print_cancel:"Annuler l'impression",save_speed_mode:"Appliquer la vitesse",save_target_nozzle:"Appliquer la buse",save_target_hotbed:"Appliquer le plateau",save_fan_speed:"Appliquer le ventilateur",save_aux_fan_speed:"Appliquer le ventilateur auxiliaire",save_box_fan_speed:"Appliquer le ventilateur du caisson"},drying_settings:{heading:"Séchage du filament",button_preset:"Préréglage {number}",button_stop_drying:"Arrêter le séchage",button_minutes:"min"},spool_settings:{heading:"Emplacement {slot}",label_select_material:"Matériau",label_select_colour:"Couleur",label_preset_colours:"Couleurs enregistrées",placeholder_material:"Choisir…"},configure:{tabs:{main:"Général",stats:"Lignes",colours:"Couleurs"},labels:{printer_id:"Imprimante",vertical:"Placer l'image au-dessus des détails",round:"Arrondir les nombres",use_24hr:"Format 24 heures",show_settings_button:"Toujours proposer les paramètres d'impression",always_show:"Garder les détails ouverts au repos",temperature_unit:"Unité de température",light_entity_id:"Lumière",power_entity_id:"Interrupteur d'alimentation",camera_entity_id:"Caméra",scale_factor:"Largeur de l'image",slot_colors:"Raccourcis de couleur",media_view:"Image affichée en premier",printer_art:"Dessin de l'imprimante",show_controls:"Afficher les boutons d'impression",show_move_buttons:"Afficher les commandes des axes",sections:"Sections supplémentaires",no_camera:"Ne jamais démarrer de caméra",monitored_stats:"Choisissez les lignes à afficher et leur ordre",add_colour:"Ajouter une couleur",remove:"Retirer",move_up:"Monter",move_down:"Descendre"},helpers:{light_entity_id:"N'importe quelle lumière que vous voulez commander depuis l'en-tête de la carte.",power_entity_id:"Une prise connectée ou un autre interrupteur qui alimente l'imprimante. Laissez vide si vous n'en avez pas.",camera_entity_id:"Laissez vide pour que la carte choisisse la caméra de l'imprimante."},options:{printer_art:{auto:"Selon mon imprimante",kobra_s1:"Fermée",kobra_s1_combo:"Fermée avec ACE",kobra_3:"Cadre ouvert",resin:"Résine",fdm:"Simple"},media_view:{auto:"Automatique",camera:"Caméra",preview:"Aperçu",printer:"Dessin de l'imprimante",printer_model:"Dessin avec modèle",none:"Rien"},sections:{filament:"Filament",insights:"Consommation et coût"},scale_factor:{1:"Même largeur que les détails",.75:"Un peu plus étroite",.5:"Moitié de la largeur des détails"}}}},panels:{initial:{printer_select:"Quelle imprimante voulez-vous ouvrir ?",no_printers:"Aucune imprimante de cette intégration n'a été trouvée."},main:{title:"Vue d'ensemble",cards:{main:{description:"Détails de l'imprimante",fields:{printer_name:"Nom",printer_id:"ID de l'imprimante",printer_mac:"Adresse MAC",printer_model:"Modèle",printer_fw_version:"Micrologiciel",printer_fw_update_available:"Mise à jour du micrologiciel",printer_online:"Connexion",printer_available:"État",curr_nozzle_temp:"Buse",curr_hotbed_temp:"Plateau",target_nozzle_temp:"Buse (cible)",target_hotbed_temp:"Plateau (cible)",job_state:"Impression",job_progress:"Avancement",ace_fw_version:"Micrologiciel de l'ACE",ace_fw_update_available:"Mise à jour de l'ACE",drying_active:"Séchage",drying_progress:"Séchage restant"}}},groups:{machine:"Machine",ace:"ACE",diagnostics:"Diagnostic"},presets:{title:"Idées de cartes",lede:"Copiez l'une d'elles dans l'éditeur de code d'une carte de tableau de bord.",full:"Tout",model:"Avec modèle",compact:"Petite",vertical:"Haute",copy:"Copier",copied:"Copié"}},files_local:{title:"Stockage de l'imprimante",cards:{}},files_udisk:{title:"Clé USB",cards:{}},files_cloud:{title:"Fichiers du cloud",cards:{}},print_no_cloud_save:{title:"Imprimer un fichier",cards:{}},print_save_in_cloud:{title:"Imprimer et garder dans le cloud",cards:{}},debug:{title:"Débogage",cards:{}},files:{empty:"Aucun fichier listé. Actualisez pour interroger l'imprimante.",confirm_delete:"Supprimer {name} ? Cette action est irréversible."},print:{file:"Fichier tranché",slots:"Emplacements de l'ACE, un par couleur du fichier (par exemple 1, 2)",slots_invalid:"Les emplacements doivent être des nombres entiers séparés par des virgules.",no_file:"Choisissez d'abord un fichier.",uploading:"Envoi en cours…",started:"Envoyé à l'imprimante."}}},nl:{title:"Anycubic-printers",common:{actions:{cancel:"annuleren",pause:"pauzeren",print:"Printen",resume:"hervatten",yes:"Ja",no:"Nee",save:"Opslaan",close:"Sluiten",delete:"Verwijderen",refresh:"Vernieuwen"},messages:{refresh_unavailable:"Deze lijst kan niet worden opgehaald via de huidige verbinding, dus vernieuwen staat uit.",no_printer:"Geen printer geselecteerd",page_not_found:"Er staat niets op dit adres.",unknown:"Onbekend"},states:{printing:"Printen",paused:"Gepauzeerd",finished:"Voltooid",failed:"Mislukt",cancelled:"Geannuleerd",downloading:"Downloaden",checking:"Controleren",preheating:"Voorverwarmen",slicing:"Slicen",levelling:"Nivelleren",idle:"Inactief",unknown:"Onbekend",offline:"Offline",moving:"In beweging",busy:"Bezig",available:"Gereed",operational:"Gereed",free:"Gereed"},values:{online:"Online",offline:"Offline",drying:"Droogt",not_drying:"Droogt niet",available:"Beschikbaar",busy:"Bezig",update_available:"Update beschikbaar",up_to_date:"Up-to-date",minutes:"min",layers:"lagen"}},card:{fallback_name:"3D-printer",buttons:{print_settings:"Printinstellingen",dry:"Drogen",runout_refill:"Automatisch bijvullen",toggle_body:"Details tonen of verbergen",light:"Printerverlichting",power:"Printervoeding"},controls:{pause:"Pauzeren",resume:"Hervatten",cancel:"Annuleren",confirm_cancel:"Deze print stoppen? Daarna kan hij niet worden hervat."},progress:{layer:"Laag {current} van {total}"},media_view:{tabs:{camera:"Camera",preview:"Printvoorbeeld",printer:"Printer",printer_model:"Printer met model"},live:"LIVE",preview_alt:"Voorbeeld van de huidige print",camera_unavailable:"De camera is op dit moment niet beschikbaar.",player_unavailable:"De videospeler kon niet worden geladen.",starting:"Video starten…"},move:{title:"Assen bewegen",step:"Stap",home_all:"Alle assen homen",home_xy:"X/Y homen",home_z:"Z homen",motors_off:"Motoren vrijgeven",x_plus:"X+",x_minus:"X−",y_plus:"Y+",y_minus:"Y−",z_plus:"Z omhoog",z_minus:"Z omlaag",moving:"Bezig met bewegen…",failed:"De printer heeft die beweging geweigerd. Home eerst alleen de Z-as en probeer het daarna opnieuw."},sections:{filament:"Filament",insights:"Verbruik en kosten"},insights:{job_cost:"Deze print",last_job_cost:"Vorige print",filament_cost_total:"Uitgegeven aan filament",job_filament_required:"Nodig voor de print",job_filament_shortfall:"Tekort",nozzle_wear_percent:"Nozzleslijtage",spool_inventory_remaining:"Over op spoelen",insufficient:"De geladen spoelen hebben misschien niet genoeg filament voor deze print.",empty:"Hier verschijnen cijfers zodra een print klaar is en de spoelgewichten zijn ingevuld."},monitored_stats:{ETA:"Klaar om",Elapsed:"Verstreken tijd",Remaining:"Resterende tijd",Status:"Status",Online:"Verbinding",Availability:"Printer",Project:"Bestand",Layer:"Laag",Hotend:"Nozzle",Bed:"Printbed","T Hotend":"Nozzle (doel)","T Bed":"Printbed (doel)","Dry Status":"Drogen","Dry Time":"Resterende droogtijd","Speed Mode":"Snelheid","Fan Speed":"Koelventilator","On Time":"Belichtingstijd","Off Time":"Pauzetijd","Bottom Time":"Belichtingstijd bodemlagen","Model Height":"Modelhoogte","Bottom Layers":"Bodemlagen","Z Up Height":"Hefhoogte","Z Up Speed":"Hefsnelheid","Z Down Speed":"Daalsnelheid"},print_settings:{heading:"Printinstellingen",confirm_heading:"Weet je het zeker?",confirm_message:"Wil je de printtaak {action}?",label_speed_mode:"Snelheid",label_nozzle_temp:"Doeltemperatuur nozzle (°C)",label_hotbed_temp:"Doeltemperatuur printbed (°C)",label_fan_speed:"Koelventilator (%)",label_aux_fan_speed:"Hulpventilator (%)",label_box_fan_speed:"Behuizingsventilator",print_pause:"Pauzeren",print_resume:"Hervatten",print_cancel:"Print annuleren",save_speed_mode:"Snelheid toepassen",save_target_nozzle:"Nozzle toepassen",save_target_hotbed:"Printbed toepassen",save_fan_speed:"Ventilator toepassen",save_aux_fan_speed:"Hulpventilator toepassen",save_box_fan_speed:"Behuizingsventilator toepassen"},drying_settings:{heading:"Filament drogen",button_preset:"Voorinstelling {number}",button_stop_drying:"Drogen stoppen",button_minutes:"min"},spool_settings:{heading:"Slot {slot}",label_select_material:"Materiaal",label_select_colour:"Kleur",label_preset_colours:"Opgeslagen kleuren",placeholder_material:"Kies…"},configure:{tabs:{main:"Algemeen",stats:"Rijen",colours:"Kleuren"},labels:{printer_id:"Printer",vertical:"Afbeelding boven de details plaatsen",round:"Getallen afronden",use_24hr:"24-uursklok",show_settings_button:"Printinstellingen altijd aanbieden",always_show:"Details open houden als de printer niets doet",temperature_unit:"Temperatuureenheid",light_entity_id:"Lamp",power_entity_id:"Aan/uit-schakelaar",camera_entity_id:"Camera",scale_factor:"Afbeeldingsbreedte",slot_colors:"Kleursnelkeuze",media_view:"Eerst getoonde afbeelding",printer_art:"Printertekening",show_controls:"Printknoppen tonen",show_move_buttons:"Asbediening tonen",sections:"Extra secties",no_camera:"Nooit een camera starten",monitored_stats:"Kies de rijen die je wilt tonen en zet ze op volgorde",add_colour:"Kleur toevoegen",remove:"Verwijderen",move_up:"Omhoog",move_down:"Omlaag"},helpers:{light_entity_id:"Elke lamp die je vanuit de kop van de kaart wilt schakelen.",power_entity_id:"Een slimme stekker of andere schakelaar die de printer van stroom voorziet. Laat leeg als je er geen hebt.",camera_entity_id:"Laat leeg om de kaart de camera van de printer te laten kiezen."},options:{printer_art:{auto:"Passend bij mijn printer",kobra_s1:"Gesloten",kobra_s1_combo:"Gesloten met ACE",kobra_3:"Open frame",resin:"Hars",fdm:"Eenvoudig"},media_view:{auto:"Automatisch",camera:"Camera",preview:"Printvoorbeeld",printer:"Printertekening",printer_model:"Tekening met model",none:"Niets"},sections:{filament:"Filament",insights:"Verbruik en kosten"},scale_factor:{1:"Even breed als de details",.75:"Iets smaller",.5:"Half zo breed als de details"}}}},panels:{initial:{printer_select:"Welke printer wil je openen?",no_printers:"Er zijn geen printers van deze integratie gevonden."},main:{title:"Overzicht",cards:{main:{description:"Printergegevens",fields:{printer_name:"Naam",printer_id:"Printer-ID",printer_mac:"MAC-adres",printer_model:"Model",printer_fw_version:"Firmware",printer_fw_update_available:"Firmware-update",printer_online:"Verbinding",printer_available:"Status",curr_nozzle_temp:"Nozzle",curr_hotbed_temp:"Printbed",target_nozzle_temp:"Nozzle (doel)",target_hotbed_temp:"Printbed (doel)",job_state:"Printtaak",job_progress:"Voortgang",ace_fw_version:"ACE-firmware",ace_fw_update_available:"ACE-update",drying_active:"Drogen",drying_progress:"Resterende droogtijd"}}},groups:{machine:"Machine",ace:"ACE",diagnostics:"Diagnose"},presets:{title:"Kaartideeën",lede:"Kopieer er een naar de code-editor van een dashboardkaart.",full:"Alles",model:"Met model",compact:"Klein",vertical:"Hoog",copy:"Kopiëren",copied:"Gekopieerd"}},files_local:{title:"Printeropslag",cards:{}},files_udisk:{title:"USB-stick",cards:{}},files_cloud:{title:"Cloudbestanden",cards:{}},print_no_cloud_save:{title:"Een bestand printen",cards:{}},print_save_in_cloud:{title:"Printen en in de cloud bewaren",cards:{}},debug:{title:"Debug",cards:{}},files:{empty:"Geen bestanden weergegeven. Vernieuw om het aan de printer te vragen.",confirm_delete:"{name} verwijderen? Dit kan niet ongedaan worden gemaakt."},print:{file:"Gesliced bestand",slots:"ACE-slots, één per kleur in het bestand (bijvoorbeeld 1, 2)",slots_invalid:"Slots moeten hele getallen zijn, gescheiden door komma's.",no_file:"Kies eerst een bestand.",uploading:"Uploaden…",started:"Naar de printer gestuurd."}}},"zh-Hans":{title:"Anycubic 打印机",common:{actions:{cancel:"取消",pause:"暂停",print:"打印",resume:"继续",yes:"是",no:"否",save:"保存",close:"关闭",delete:"删除",refresh:"刷新"},messages:{refresh_unavailable:"无法通过当前连接获取此列表，因此已关闭刷新。",no_printer:"未选择打印机",page_not_found:"此地址下没有内容。",unknown:"未知"},states:{printing:"打印中",paused:"已暂停",finished:"已完成",failed:"失败",cancelled:"已取消",downloading:"下载中",checking:"检查中",preheating:"预热中",slicing:"切片中",levelling:"调平中",idle:"空闲",unknown:"未知",offline:"离线",moving:"移动中",busy:"忙碌",available:"就绪",operational:"就绪",free:"就绪"},values:{online:"在线",offline:"离线",drying:"烘干中",not_drying:"未在烘干",available:"可用",busy:"忙碌",update_available:"有可用更新",up_to_date:"最新",minutes:"分钟",layers:"层"}},card:{fallback_name:"3D 打印机",buttons:{print_settings:"打印设置",dry:"烘干",runout_refill:"断料续料",toggle_body:"显示或隐藏详情",light:"打印机灯光",power:"打印机电源"},controls:{pause:"暂停",resume:"继续",cancel:"取消",confirm_cancel:"要停止此次打印吗？停止后将无法继续。"},progress:{layer:"第 {current} 层，共 {total} 层"},media_view:{tabs:{camera:"摄像头",preview:"打印预览",printer:"打印机",printer_model:"打印机与模型"},live:"实时",preview_alt:"当前打印任务的预览图",camera_unavailable:"摄像头暂时不可用。",player_unavailable:"无法加载视频播放器。",starting:"正在启动视频…"},move:{title:"移动轴",step:"步长",home_all:"所有轴归零",home_xy:"X/Y 归零",home_z:"Z 归零",motors_off:"释放电机",x_plus:"X+",x_minus:"X−",y_plus:"Y+",y_minus:"Y−",z_plus:"Z 上升",z_minus:"Z 下降",moving:"移动中…",failed:"打印机拒绝了该移动。请先单独将 Z 轴归零，然后重试。"},sections:{filament:"耗材",insights:"用量与成本"},insights:{job_cost:"本次打印",last_job_cost:"上次打印",filament_cost_total:"耗材总花费",job_filament_required:"本次打印需要",job_filament_shortfall:"缺少",nozzle_wear_percent:"喷嘴磨损",spool_inventory_remaining:"料盘剩余",insufficient:"已装载的料盘可能没有足够的耗材完成此次打印。",empty:"打印完成并填写料盘重量后，这里会显示数据。"},monitored_stats:{ETA:"预计完成",Elapsed:"已用时间",Remaining:"剩余时间",Status:"状态",Online:"连接",Availability:"打印机",Project:"文件",Layer:"层",Hotend:"喷嘴",Bed:"热床","T Hotend":"喷嘴目标","T Bed":"热床目标","Dry Status":"烘干","Dry Time":"烘干剩余","Speed Mode":"速度","Fan Speed":"模型风扇","On Time":"曝光时间","Off Time":"灭灯时间","Bottom Time":"底层曝光时间","Model Height":"模型高度","Bottom Layers":"底层数","Z Up Height":"抬升高度","Z Up Speed":"抬升速度","Z Down Speed":"下降速度"},print_settings:{heading:"打印设置",confirm_heading:"您确定吗？",confirm_message:"您要{action}打印吗？",label_speed_mode:"速度",label_nozzle_temp:"喷嘴目标温度（°C）",label_hotbed_temp:"热床目标温度（°C）",label_fan_speed:"模型风扇（%）",label_aux_fan_speed:"辅助风扇（%）",label_box_fan_speed:"腔体风扇",print_pause:"暂停",print_resume:"继续",print_cancel:"取消打印",save_speed_mode:"应用速度",save_target_nozzle:"应用喷嘴温度",save_target_hotbed:"应用热床温度",save_fan_speed:"应用风扇",save_aux_fan_speed:"应用辅助风扇",save_box_fan_speed:"应用腔体风扇"},drying_settings:{heading:"耗材烘干",button_preset:"预设 {number}",button_stop_drying:"停止烘干",button_minutes:"分钟"},spool_settings:{heading:"槽位 {slot}",label_select_material:"材料",label_select_colour:"颜色",label_preset_colours:"已保存的颜色",placeholder_material:"请选择…"},configure:{tabs:{main:"常规",stats:"行",colours:"颜色"},labels:{printer_id:"打印机",vertical:"将图片放在详情上方",round:"数字取整",use_24hr:"24 小时制",show_settings_button:"始终提供打印设置",always_show:"空闲时保持详情展开",temperature_unit:"温度单位",light_entity_id:"灯光",power_entity_id:"电源开关",camera_entity_id:"摄像头",scale_factor:"图片宽度",slot_colors:"颜色快捷方式",media_view:"首先显示的画面",printer_art:"打印机示意图",show_controls:"显示打印按钮",show_move_buttons:"显示轴控制",sections:"附加部分",no_camera:"从不启动摄像头",monitored_stats:"选择要显示的行并排序",add_colour:"添加颜色",remove:"移除",move_up:"上移",move_down:"下移"},helpers:{light_entity_id:"任意一个您想从卡片标题栏开关的灯。",power_entity_id:"为打印机供电的智能插座或其他开关。如果没有，请留空。",camera_entity_id:"留空则由卡片选择打印机的摄像头。"},options:{printer_art:{auto:"匹配我的打印机",kobra_s1:"封闭式",kobra_s1_combo:"封闭式，带 ACE",kobra_3:"开放式框架",resin:"树脂",fdm:"简单"},media_view:{auto:"自动",camera:"摄像头",preview:"打印预览",printer:"打印机示意图",printer_model:"示意图与模型",none:"无"},sections:{filament:"耗材",insights:"用量与成本"},scale_factor:{1:"与详情同宽",.75:"稍窄",.5:"详情宽度的一半"}}}},panels:{initial:{printer_select:"您要打开哪台打印机？",no_printers:"未找到此集成的打印机。"},main:{title:"概览",cards:{main:{description:"打印机详情",fields:{printer_name:"名称",printer_id:"打印机 ID",printer_mac:"MAC 地址",printer_model:"型号",printer_fw_version:"固件",printer_fw_update_available:"固件更新",printer_online:"连接",printer_available:"状态",curr_nozzle_temp:"喷嘴",curr_hotbed_temp:"热床",target_nozzle_temp:"喷嘴目标",target_hotbed_temp:"热床目标",job_state:"打印任务",job_progress:"进度",ace_fw_version:"ACE 固件",ace_fw_update_available:"ACE 更新",drying_active:"烘干",drying_progress:"烘干剩余"}}},groups:{machine:"设备",ace:"ACE",diagnostics:"诊断"},presets:{title:"卡片示例",lede:"将其中一个复制到仪表盘卡片的代码编辑器中。",full:"全部",model:"带模型",compact:"小巧",vertical:"竖版",copy:"复制",copied:"已复制"}},files_local:{title:"打印机存储",cards:{}},files_udisk:{title:"U 盘",cards:{}},files_cloud:{title:"云端文件",cards:{}},print_no_cloud_save:{title:"打印文件",cards:{}},print_save_in_cloud:{title:"打印并保存到云端",cards:{}},debug:{title:"调试",cards:{}},files:{empty:"没有列出文件。刷新以向打印机查询。",confirm_delete:"要删除 {name} 吗？此操作无法撤销。"},print:{file:"切片文件",slots:"ACE 槽位，文件中每种颜色一个（例如 1, 2）",slots_invalid:"槽位必须是以逗号分隔的整数，全角或半角逗号均可。",no_file:"请先选择文件。",uploading:"正在上传…",started:"已发送到打印机。"}}}};function Ue(e,t){let i=e;for(const e of t.split(".")){if(void 0===i||"string"==typeof i)return;i=i[e]}return"string"==typeof i?i:void 0}function Fe(e,t,i){let r;for(const i of function(e){const t=[];if(e){t.push(e);const i=e.split("-")[0];i!==e&&t.push(i)}return t.push("en"),t}(e))if(r=Ue(Oe[i],t),void 0!==r)break;if(void 0!==r)return i?r.replace(/\{(\w+)\}/g,(e,t)=>t in i?String(i[t]):e):r}function Re(e,t,i){return Fe(e,t,i)??t}function Ze(e,t){if(!t)return Re(e,"common.states.unknown");const i=Fe(e,`common.states.${t.toLowerCase()}`);return i||((r=t)?r.replace(/_/g," ").split(" ").filter(e=>""!==e).map(e=>e.charAt(0).toUpperCase()+e.slice(1).toLowerCase()).join(" "):Ve);var r}function qe(e,t,i){if(e?.formatEntityState&&t&&i&&t.state.toLowerCase()===i.toLowerCase())try{const i=e.formatEntityState(t);if(i&&i!==t.state)return i}catch{}return Ze(e?.language,i)}function Ke(e,t=24){return Z`<svg class="mdi" viewBox="0 0 24 24" width=${t} height=${t} aria-hidden="true" focusable="false"><path d=${e} fill="currentColor"></path></svg>`}const Ge=s`
  :host {
    --ac-accent: var(--state-active-color, var(--primary-color, #03a9f4));
    --ac-activity: var(--warning-color, #ffa600);
    --ac-printing: var(--success-color, #43a047);
    --ac-healthy: var(--info-color, #039be5);
    --ac-problem: var(--error-color, #db4437);
    --ac-radius: var(--ha-card-border-radius, 12px);
    --ac-muted: var(--secondary-text-color, #727272);
    --ac-divider: var(--divider-color, rgba(0, 0, 0, 0.12));
    --ac-surface: var(--card-background-color, var(--ha-card-background, #fff));
    --ac-surface-2: var(--secondary-background-color, #f3f3f3);
  }
  .mdi {
    display: block;
    flex: none;
  }
  button {
    font: inherit;
    color: inherit;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    min-height: 36px;
    padding: 0 14px;
    border-radius: 18px;
    border: 1px solid var(--ac-divider);
    background: var(--ac-surface-2);
    color: var(--primary-text-color);
    cursor: pointer;
    font-weight: 500;
    font-size: 14px;
    transition: background 120ms ease, opacity 120ms ease;
  }
  .btn:hover:not([disabled]) {
    background: color-mix(in srgb, var(--ac-accent) 14%, var(--ac-surface-2));
  }
  .btn:focus-visible,
  .icon-btn:focus-visible,
  .chip:focus-visible {
    outline: 2px solid var(--ac-accent);
    outline-offset: 2px;
  }
  .btn[disabled],
  .icon-btn[disabled],
  .chip[disabled] {
    opacity: 0.45;
    cursor: default;
  }
  .btn.primary {
    background: var(--ac-accent);
    border-color: transparent;
    color: var(--text-primary-color, #fff);
  }
  .btn.danger {
    background: color-mix(in srgb, var(--ac-problem) 14%, var(--ac-surface));
    border-color: color-mix(in srgb, var(--ac-problem) 40%, transparent);
    color: var(--ac-problem);
  }
  .icon-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 40px;
    height: 40px;
    border-radius: 50%;
    border: none;
    background: transparent;
    cursor: pointer;
    color: var(--ac-muted);
  }
  .icon-btn:hover:not([disabled]) {
    background: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
  }
  .icon-btn.on {
    color: var(--ac-activity);
  }
  .chip {
    border: 1px solid var(--ac-divider);
    background: transparent;
    border-radius: 16px;
    padding: 4px 12px;
    cursor: pointer;
    font-size: 13px;
  }
  .chip.selected {
    background: var(--ac-accent);
    color: var(--text-primary-color, #fff);
    border-color: transparent;
  }
  .muted {
    color: var(--ac-muted);
  }
  .note {
    font-size: 13px;
    color: var(--ac-muted);
    margin: 8px 0 0;
  }
  .warn {
    font-size: 13px;
    color: var(--ac-activity);
    display: flex;
    gap: 6px;
    align-items: flex-start;
  }
  input,
  select {
    font: inherit;
    color: var(--primary-text-color);
    background: var(--ac-surface);
    border: 1px solid var(--ac-divider);
    border-radius: 8px;
    padding: 8px 10px;
    min-height: 38px;
    box-sizing: border-box;
  }
  .visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
  }
`,We="1.0.0-beta.7",Ye=["PLA","PETG","ABS","PACF","PC","ASA","HIPS","PA","PLA_SE"];function Xe(e){return{config_entry:e.configEntry,device_id:e.deviceId}}async function Je(e,t,i,r={}){if(!t.deviceId||!t.configEntry)throw new Error("No printer selected");await e.callService($e,i,{...Xe(t),...r})}async function Qe(e,t,i){const r=t.id(i,"button");r&&await e.callService("button","press",{entity_id:r})}async function et(e,t){t&&await e.callService("homeassistant","toggle",{entity_id:t})}const tt={black:"#1b1b1b",white:"#f4f4f4",grey:"#8a8a8a",gray:"#8a8a8a",silver:"#c0c4c8",red:"#d32f2f",orange:"#f57c00",yellow:"#fbc02d",green:"#388e3c",blue:"#1976d2",purple:"#7b1fa2",pink:"#ec6fa4",brown:"#795548",clear:"#dfe9ee",natural:"#e8dcc0",transparent:"#dfe9ee"};function it(e){return Math.round(Math.min(255,Math.max(0,e))).toString(16).padStart(2,"0")}function rt([e,t,i]){return`#${it(e)}${it(t)}${it(i)}`}function nt(e){const t=/^#?([0-9a-f]{6})$/i.exec(e.trim());if(!t)return;const i=parseInt(t[1],16);return[i>>16&255,i>>8&255,255&i]}function at(e){if("string"!=typeof e)return;const t=e.trim().toLowerCase();if(""===t)return;if(tt[t])return tt[t];const i=/^#?([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/.exec(t);if(i){const e=i[1];return 3===e.length?`#${e[0]}${e[0]}${e[1]}${e[1]}${e[2]}${e[2]}`:`#${e.slice(0,6)}`}return/^(rgb|rgba|hsl|hsla)\(\s*[-\d.%\s,/deg]+\)$/.test(t)?t:void 0}function st(e){if(!Array.isArray(e)||e.length<3)return;const t=e.slice(0,3).map(Number);return t.some(e=>!Number.isFinite(e))?void 0:t}function ot(e){if(!e)return;const t=at(e.color_hex);if(t)return t;const i=st(e.color);return i?rt(i):void 0}function lt(e,t){return void 0!==e&&void 0!==t&&t>20?Math.min(1,Math.max(0,(e-20)/(t-20))):0}const ct=["printing","preheating","paused","downloading","checking"];function dt(e,t,i){return Se(e)?"off"===t?"offline":Se(i)?"unknown":String(i).toLowerCase():String(e).toLowerCase()}function pt(e){return dt(e.entity("job_state")?.state,e.entity("printer_online","binary_sensor")?.state,e.entity("current_status")?.state)}function ut(e,t){for(const i of["job_state","current_status"]){const r=e.entity(i);if(r&&!Se(r.state)&&r.state.toLowerCase()===t)return r}}function ht(e){return e.value("job_state")?.toLowerCase()}function mt(e){const t=ht(e);return void 0!==t&&ct.includes(t)}function gt(e){return"paused"===ht(e)}function _t(e){return mt(e)&&!gt(e)}function ft(e){return!!e&&(e.includes("fail")||e.includes("error"))}class bt extends ce{constructor(){super(...arguments),this.open=!1,this.heading="",this.closeLabel="Close",this.onKey=e=>{this.open&&"Escape"===e.key&&this.dismiss()}}connectedCallback(){super.connectedCallback(),window.addEventListener("keydown",this.onKey)}disconnectedCallback(){window.removeEventListener("keydown",this.onKey),super.disconnectedCallback()}dismiss(){be(this,"dialog-closed")}render(){return this.open?R`<div class="backdrop" @click=${e=>e.target===e.currentTarget&&this.dismiss()}>
      <div class="panel" role="dialog" aria-modal="true" aria-label=${this.heading}>
        <header>
          <h2>${this.heading}</h2>
          <button class="icon-btn" title=${this.closeLabel} aria-label=${this.closeLabel} @click=${this.dismiss}>
            ${Ke("M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z")}
          </button>
        </header>
        <slot></slot>
      </div>
    </div>`:K}}bt.properties={open:{type:Boolean,reflect:!0},heading:{type:String},closeLabel:{type:String}},bt.styles=[Ge,s`
      :host {
        display: contents;
      }
      .backdrop {
        position: fixed;
        inset: 0;
        z-index: 10;
        display: flex;
        align-items: center;
        justify-content: center;
        background: rgba(0, 0, 0, 0.45);
        animation: fade 160ms ease-out;
      }
      .panel {
        width: 80%;
        max-width: 600px;
        max-height: 88vh;
        overflow: auto;
        box-sizing: border-box;
        background: var(--ac-surface);
        color: var(--primary-text-color);
        border-radius: var(--ac-radius);
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.35);
        padding: 12px 20px 20px;
        animation: pop 160ms ease-out;
      }
      header {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 8px;
      }
      h2 {
        flex: 1;
        margin: 0;
        font-size: 18px;
        font-weight: 500;
      }
      @media (max-width: 600px) {
        .panel {
          width: 95%;
        }
      }
      @keyframes fade {
        from {
          opacity: 0;
        }
      }
      @keyframes pop {
        from {
          opacity: 0;
          transform: scale(0.94);
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .backdrop,
        .panel {
          animation: none;
        }
      }
    `],fe("anycubic-dialog",bt);const vt=s`
  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: 8px;
    margin: 12px 0;
  }
  .row label {
    display: flex;
    flex-direction: column;
    gap: 4px;
    flex: 1 1 160px;
    font-size: 13px;
    color: var(--ac-muted);
  }
  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 8px 0 4px;
  }
  .stack {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .swatches {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .swatch {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    border: 2px solid var(--ac-divider);
    cursor: pointer;
    padding: 0;
  }
  input[type="color"] {
    width: 64px;
    height: 40px;
    padding: 2px;
  }
  p {
    margin: 8px 0;
  }
`;class yt extends ce{constructor(){super(...arguments),this.open=!1,this.busy=!1}t(e,t){return Re(this.hass?.language,e,t)}close(){be(this,"dialog-closed")}async run(e,t=!0){if(!this.busy){this.busy=!0;try{await e(),t&&this.close()}catch(e){console.error("anycubic-card:",e)}finally{this.busy=!1}}}}yt.properties={hass:{attribute:!1},printer:{attribute:!1},open:{type:Boolean},busy:{state:!0}},yt.styles=[Ge,vt];class $t extends ce{constructor(){super(...arguments),this.open=!1,this.heading="",this.message=""}render(){const e=e=>Re(this.hass?.language,e);return R`<anycubic-dialog .open=${this.open} .heading=${this.heading} .closeLabel=${e("common.actions.close")}>
      <p>${this.message}</p>
      <div class="buttons">
        <button class="btn danger" @click=${()=>be(this,"confirmed")}>${e("common.actions.yes")}</button>
        <button class="btn" @click=${()=>be(this,"dialog-closed")}>${e("common.actions.no")}</button>
      </div>
    </anycubic-dialog>`}}$t.properties={hass:{attribute:!1},open:{type:Boolean},heading:{type:String},message:{type:String}},$t.styles=[Ge,vt];class wt extends yt{constructor(){super(...arguments),this.edits={}}willUpdate(e){e.has("open")&&this.open&&(this.confirm=void 0,this.edits={})}live(e){const t=this.printer;if(!t)return"";switch(e){case"speed":{const e=t.attr("job_speed_mode","print_speed_mode_code");return null==e?"":String(e)}case"nozzle":return t.value("target_nozzle_temp")??"";case"bed":return t.value("target_hotbed_temp")??"";case"fan":return t.value("fan_speed_pct")??""}}val(e){return this.edits[e]??this.live(e)}edit(e,t){this.edits={...this.edits,[e]:t}}save(e){const t=this.hass,i=this.printer,r=Number(this.val(e));if(!t||!i||""===this.val(e)||!Number.isFinite(r))return;const n={speed:["change_print_speed_mode",{speed_mode:Math.round(r)}],nozzle:["change_print_target_nozzle_temperature",{temperature:Math.round(r)}],bed:["change_print_target_hotbed_temperature",{temperature:Math.round(r)}],fan:["change_print_fan_speed",{speed:Math.round(r)}]},[a,s]=n[e];this.run(()=>Je(t,i,a,s))}numberRow(e,t,i,r,n){return R`<div class="row">
      <label
        >${this.t(`card.print_settings.${t}`)}
        <input
          type="number"
          inputmode="numeric"
          .value=${this.val(e)}
          min=${r??K}
          max=${n??K}
          ?disabled=${this.busy}
          @input=${t=>this.edit(e,t.target.value)}
          @keydown=${t=>"Enter"===t.key&&this.save(e)}
      /></label>
      <button class="btn" ?disabled=${this.busy} @click=${()=>this.save(e)}>${this.t(`card.print_settings.${i}`)}</button>
    </div>`}renderConfirm(e){return R`<p>${function(e,t){const i=Re(e,`common.actions.${t}`);return Re(e,"card.print_settings.confirm_message",{action:i})}(this.hass?.language,e)}</p>
      <div class="buttons">
        <button
          class="btn danger"
          ?disabled=${this.busy}
          @click=${()=>this.run(()=>Qe(this.hass,this.printer,`${e}_print`))}
        >
          ${this.t("common.actions.yes")}
        </button>
        <button class="btn" ?disabled=${this.busy} @click=${()=>this.confirm=void 0}>${this.t("common.actions.no")}</button>
      </div>`}renderSettings(){const e=this.printer;if(!e)return K;const t=e.attr("job_speed_mode","available_modes"),i=mt(e),r=gt(e),n=e.attr("target_nozzle_temp","limit_min"),a=e.attr("target_nozzle_temp","limit_max"),s=e.attr("target_hotbed_temp","limit_min"),o=e.attr("target_hotbed_temp","limit_max");return R`<div class="buttons">
        <button class="btn" ?disabled=${!e.usable("pause_print","button")||!i||r} @click=${()=>this.confirm="pause"}>
          ${this.t("card.print_settings.print_pause")}
        </button>
        <button class="btn" ?disabled=${!e.usable("resume_print","button")||!r} @click=${()=>this.confirm="resume"}>
          ${this.t("card.print_settings.print_resume")}
        </button>
        <button class="btn danger" ?disabled=${!e.usable("cancel_print","button")||!i} @click=${()=>this.confirm="cancel"}>
          ${this.t("card.print_settings.print_cancel")}
        </button>
      </div>
      ${e.isFilament?R`${Array.isArray(t)&&t.length?R`<div class="row">
                <label
                  >${this.t("card.print_settings.label_speed_mode")}
                  <select
                    .value=${this.val("speed")}
                    ?disabled=${this.busy}
                    @change=${e=>this.edit("speed",e.target.value)}
                  >
                    ${t.map(e=>R`<option value=${String(e.mode)} ?selected=${String(e.mode)===this.val("speed")}>${e.description}</option>`)}
                  </select></label
                >
                <button class="btn" ?disabled=${this.busy} @click=${()=>this.save("speed")}>
                  ${this.t("card.print_settings.save_speed_mode")}
                </button>
              </div>`:K}
          ${this.numberRow("nozzle","label_nozzle_temp","save_target_nozzle",n,a)}
          ${this.numberRow("bed","label_hotbed_temp","save_target_hotbed",s,o)}
          ${this.numberRow("fan","label_fan_speed","save_fan_speed",0,100)}`:K}`}render(){const e=this.confirm?this.t("card.print_settings.confirm_heading"):this.t("card.print_settings.heading");return R`<anycubic-dialog .open=${this.open} .heading=${e} .closeLabel=${this.t("common.actions.close")}>
      ${this.confirm?this.renderConfirm(this.confirm):this.renderSettings()}
    </anycubic-dialog>`}}wt.properties={...yt.properties,confirm:{state:!0},edits:{state:!0}};class xt extends yt{constructor(){super(...arguments),this.unit=0,this.presets=[],this.material="",this.colour="#ffffff"}willUpdate(e){if((e.has("open")||e.has("spool"))&&this.open&&this.spool){const e=this.spool.material?.toUpperCase().replace(/\s+/g,"_");this.material=e&&Ye.includes(e)?e:"";const t=function(e){const t=st(e?.color);if(t)return t;const i=at(e?.color_hex);return i?.startsWith("#")?nt(i):void 0}(this.spool.raw);this.colour=t?rt(t):"#ffffff"}}save(){const e=nt(this.colour);if(!(this.material&&e&&this.spool&&this.hass&&this.printer))return;const[t,i,r]=e;this.run(()=>Je(this.hass,this.printer,`multi_color_box_set_slot_${this.material.toLowerCase()}`,{box_id:this.unit,slot_number:this.spool.slot,slot_color_red:t,slot_color_green:i,slot_color_blue:r}))}render(){const e=this.presets.map(e=>({raw:e,css:at(e)})).filter(e=>!!e.css);return R`<anycubic-dialog
      .open=${this.open}
      .heading=${this.t("card.spool_settings.heading",{slot:this.spool?.slot??""})}
      .closeLabel=${this.t("common.actions.close")}
    >
      <div class="row">
        <label
          >${this.t("card.spool_settings.label_select_material")}
          <select .value=${this.material} @change=${e=>this.material=e.target.value}>
            <option value="" ?selected=${!this.material} disabled>${this.t("card.spool_settings.placeholder_material")} (PLA)</option>
            ${Ye.map(e=>R`<option value=${e} ?selected=${e===this.material}>${e.replace("_"," ")}</option>`)}
          </select></label
        >
      </div>
      ${e.length?R`<p class="muted">${this.t("card.spool_settings.label_preset_colours")}</p>
            <div class="swatches">
              ${e.map(e=>R`<button
                  class="swatch"
                  style="background:${e.css}"
                  title=${e.raw}
                  aria-label=${e.raw}
                  @click=${()=>{const t=e.css.startsWith("#")?e.css:void 0;this.colour=t||(function(e){if("undefined"==typeof document)return;const t=document.createElement("canvas").getContext("2d");if(!t)return;t.fillStyle="#000000",t.fillStyle=e;const i=t.fillStyle;return"string"==typeof i&&i.startsWith("#")?i:void 0}(e.css)??this.colour)}}
                ></button>`)}
            </div>`:K}
      <div class="row">
        <label
          >${this.t("card.spool_settings.label_select_colour")}
          <input type="color" .value=${this.colour} @input=${e=>this.colour=e.target.value}
        /></label>
      </div>
      <div class="buttons">
        <button class="btn primary" ?disabled=${this.busy||!this.material} @click=${this.save}>${this.t("common.actions.save")}</button>
      </div>
    </anycubic-dialog>`}}xt.properties={...yt.properties,unit:{type:Number},spool:{attribute:!1},presets:{attribute:!1},material:{state:!0},colour:{state:!0}};class kt extends yt{constructor(){super(...arguments),this.unit=0}render(){const e=this.printer,t=1===this.unit?"secondary_":"",i=e=>"number"==typeof e&&Number.isFinite(e)&&e>0,r=[1,2,3,4].map(i=>{const r=`${t}drying_start_preset_${i}`;return{n:i,key:r,duration:e?.attr(r,"duration","button"),temp:e?.attr(r,"temperature","button")}}).filter(({key:t,duration:r,temp:n})=>e?.usable(t,"button")&&i(r)&&i(n)),n=`${t}drying_stop`,a=Me(this.hass);return R`<anycubic-dialog
      .open=${this.open}
      .heading=${this.t("card.drying_settings.heading")}
      .closeLabel=${this.t("common.actions.close")}
    >
      <div class="stack">
        ${r.map(({n:t,key:i,duration:r,temp:n})=>R`<button class="btn" ?disabled=${this.busy} @click=${()=>this.run(()=>Qe(this.hass,e,i))}>
            ${this.t("card.drying_settings.button_preset",{number:t})} — ${je(r,a)}
            ${this.t("card.drying_settings.button_minutes")} @ ${je(n,a)}°C
          </button>`)}
        ${e?.id(n,"button")?R`<button class="btn danger" ?disabled=${this.busy} @click=${()=>this.run(()=>Qe(this.hass,e,n))}>
              ${this.t("card.drying_settings.button_stop_drying")}
            </button>`:K}
      </div>
    </anycubic-dialog>`}}function At(e,t){return e.usable(`request_file_list_${t}`,"button")}kt.properties={...yt.properties,unit:{type:Number}},fe("anycubic-confirm",$t),fe("anycubic-print-settings",wt),fe("anycubic-spool-editor",xt),fe("anycubic-drying",kt);class Ct extends ce{constructor(){super(...arguments),this.source="local",this.refreshing=!1,this.deleting=!1}t(e,t){return Re(this.hass?.language,e,t)}async refresh(e){if(!this.refreshing&&this.hass&&At(e,this.source)){this.refreshing=!0;try{await Qe(this.hass,e,`request_file_list_${this.source}`)}catch(e){console.error("anycubic panel:",e)}finally{this.refreshing=!1}}}async deleteFile(e,t){if(this.confirm=void 0,!this.deleting&&this.hass){this.deleting=!0;try{if("cloud"===this.source){if("number"!=typeof t.id)return;await Je(this.hass,e,"delete_file_cloud",{file_id:t.id})}else await Je(this.hass,e,`delete_file_${this.source}`,{filename:t.name})}catch(e){console.error("anycubic panel:",e)}finally{this.deleting=!1}}}render(){const e=new ze(this.hass,this.deviceId),t=e.attr(`file_list_${this.source}`,"file_info"),i=Array.isArray(t)?t.filter(e=>e&&"string"==typeof e.name):[],r=At(e,this.source);return R`<ha-card>
      <div class="bar">
        ${r?K:R`<p class="note">${this.t("common.messages.refresh_unavailable")}</p>`}
        <button class="btn" ?disabled=${!r||this.refreshing} @click=${()=>this.refresh(e)}>
          ${Ke("M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z",18)} ${this.t("common.actions.refresh")}
        </button>
      </div>
      ${i.length?R`<ul>
            ${i.map(e=>R`<li>
                <span class="name">${e.name}</span>
                <button
                  class="icon-btn"
                  title=${this.t("common.actions.delete")}
                  aria-label=${`${this.t("common.actions.delete")} ${e.name}`}
                  ?disabled=${this.deleting}
                  @click=${()=>this.confirm=e}
                >
                  ${Ke("M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z")}
                </button>
              </li>`)}
          </ul>`:R`<p class="note">${this.t("panels.files.empty")}</p>`}
      <anycubic-confirm
        .hass=${this.hass}
        .open=${void 0!==this.confirm}
        .heading=${this.t("common.actions.delete")}
        .message=${this.t("panels.files.confirm_delete",{name:this.confirm?.name??""})}
        @dialog-closed=${()=>this.confirm=void 0}
        @confirmed=${()=>this.confirm&&this.deleteFile(e,this.confirm)}
      ></anycubic-confirm>
    </ha-card>`}}Ct.properties={hass:{attribute:!1},deviceId:{type:String},source:{type:String},refreshing:{state:!0},deleting:{state:!0},confirm:{state:!0}},Ct.styles=[Ge,s`
      ha-card {
        display: block;
        padding: 16px;
      }
      .bar {
        display: flex;
        justify-content: flex-end;
        align-items: center;
        gap: 8px;
        margin-bottom: 8px;
      }
      .bar .note {
        flex: 1;
        margin: 0;
      }
      ul {
        list-style: none;
        margin: 0;
        padding: 0;
      }
      li {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 4px 0;
        border-bottom: 1px solid var(--ac-divider);
      }
      li:last-child {
        border-bottom: none;
      }
      .name {
        flex: 1;
        overflow-wrap: anywhere;
      }
    `],fe("anycubic-files-page",Ct);const St=["Dry Status","Dry Time"],zt=[...new Set(["Status","Online","Availability","Project","Layer","ETA","Elapsed","Remaining","Hotend","Bed","T Hotend","T Bed","Dry Status","Dry Time","Speed Mode","Fan Speed","On Time","Off Time","Bottom Time","Model Height","Bottom Layers","Z Up Height","Z Up Speed","Z Down Speed"])],Mt=["auto","camera","preview","printer","printer_model","none"],Lt=["auto","kobra_s1","kobra_s1_combo","kobra_3","resin","fdm"],Et=["filament","insights"],Ht=Object.freeze({vertical:!1,round:!0,use_24hr:!0,temperatureUnit:"C",monitoredStats:["Status","ETA","Elapsed","Remaining"],scaleFactor:1,slotColors:[],showSettingsButton:!1,alwaysShow:!1,mediaView:"auto",printerArt:"auto",showMoveButtons:!1,showControls:!0,sections:["filament"],noCamera:!1}),Dt=Object.freeze({...Ht,showSettingsButton:!0,alwaysShow:!0,showMoveButtons:!0,monitoredStats:void 0});function jt(e,t){if("boolean"==typeof e)return e;if("string"==typeof e){const t=e.trim().toLowerCase();if("true"===t)return!0;if("false"===t)return!1}return t}function Vt(e){if("number"==typeof e&&Number.isFinite(e))return String(e);if("string"!=typeof e)return;const t=e.trim();return""===t?void 0:t}function Pt(e){return"string"==typeof e?""===e.trim()?[]:[e.trim()]:Array.isArray(e)?e.filter(e=>"string"==typeof e).map(e=>e.trim()).filter(e=>""!==e):void 0}function Tt(e,t,i){if("string"!=typeof e)return i;const r=e.trim();return t.includes(r)?r:i}function It(e,t){const i="number"==typeof e?e:"string"==typeof e?Number(e):NaN;return!Number.isFinite(i)||i<=0?void 0===e?t:1:i}function Bt(e,t){if("string"!=typeof e)return t;const i=e.trim().toUpperCase().replace("°","");return"F"===i?"F":"C"===i?"C":t}function Nt(e,t=Ht){const i=e??{},r=Pt(i.monitoredStats),n=Pt(i.sections),a="boolean"==typeof i.showMoveButtons||"string"==typeof i.showMoveButtons?jt(i.showMoveButtons,t.showMoveButtons):function(e){const t=Pt(e?.sections);return void 0!==t&&t.includes("move")}(i)||t.showMoveButtons;return{printer_id:Vt(i.printer_id),vertical:jt(i.vertical,t.vertical),round:jt(i.round,t.round),use_24hr:jt(i.use_24hr,t.use_24hr),temperatureUnit:Bt(i.temperatureUnit,t.temperatureUnit),lightEntityId:Vt(i.lightEntityId),powerEntityId:Vt(i.powerEntityId),cameraEntityId:Vt(i.cameraEntityId),monitoredStats:void 0!==r?r.filter(e=>zt.includes(e)):t.monitoredStats?[...t.monitoredStats]:void 0,scaleFactor:It(i.scaleFactor,t.scaleFactor),slotColors:Pt(i.slotColors)??[...t.slotColors],showSettingsButton:jt(i.showSettingsButton,t.showSettingsButton),alwaysShow:jt(i.alwaysShow,t.alwaysShow),mediaView:Tt(i.mediaView,Mt,t.mediaView),printerArt:Tt(i.printerArt,Lt,t.printerArt),showMoveButtons:a,showControls:jt(i.showControls,t.showControls),sections:void 0!==n?Et.filter(e=>n.includes(e)):[...t.sections],noCamera:jt(i.noCamera,t.noCamera)}}function Ot(e){return"string"==typeof e?""===e||/^[\s\-?:,[\]{}#&*!|>'"%@`]|: |\s#|\s$/.test(e)||/^(true|false|null|yes|no|on|off|~|[-+.\d].*)$/i.test(e)?JSON.stringify(e):e:String(e)}function Ut(e,t){const i=0===t?"ace_spools":"secondary_ace_spools",r=e.aceActive(t),n=e.attr(i,"spool_info"),a=e.attr(i,"box_info"),s=0===t?0:4,o=(Array.isArray(n)?n:[]).map((t,i)=>{const r="number"==typeof t?.slot?t.slot:i+1;return{slot:r,colour:ot(t),material:"string"==typeof t?.material_type&&t.material_type?t.material_type:void 0,loaded:!1!==t?.spool_loaded,percent:e.num(`ace_slot_${r+s}_filament_remaining_percent`),raw:t??{}}}),l="number"==typeof a?.loaded_slot?a.loaded_slot:void 0;return{index:t,active:r,slots:o,loadedSlot:r?l:void 0}}function Ft(e){const t=e[0];if(t?.loadedSlot)return{unit:0,slot:t.loadedSlot};const i=e[1];return i?.loadedSlot?{unit:1,slot:i.loadedSlot}:{unit:0,slot:1}}function Rt(e){const{unit:t,slot:i}=Ft(e);return e[t]?.slots.find(e=>e.slot===i)?.colour}const Zt=[[["kobra s1"],"enclosed"],[["kobra 3"],"bedslinger"],[["kobra 2"],"bedslinger"],[["photon","mono","m5s","m7"],"resin"],[["kobra"],"bedslinger"]];function qt(e){const t=(e??"").toLowerCase();for(const[e,i]of Zt)if(e.some(e=>t.includes(e)))return i;return"generic"}const Kt=110,Gt={enclosed:{x:100,y:36,w:280,h:196},bedslinger:{x:110,y:30,w:260,h:200},resin:{x:130,y:30,w:220,h:170},generic:{x:112,y:22,w:256,h:230}},Wt=214,Yt=246,Xt=204,Jt=236;const Qt="#ffb300",ei="#ffd27a";function ti(e){return function(e,t,i){const r=nt(e)??[0,0,0],n=nt(t)??[0,0,0],a=Math.min(1,Math.max(0,i));return rt([r[0]+(n[0]-r[0])*a,r[1]+(n[1]-r[1])*a,r[2]+(n[2]-r[2])*a])}(Qt,"#ff3d00",e)}function ii(e,t,i){const r="M0 -2 C 6 -14, 14 -10, 12 -2 Z";return Z`<g transform="translate(${e} ${t})" class="a-fan ${i?"on":""}">
    <circle r="18" class="a-hole a-line"></circle>
    <g class=${i?"spin":""}>
      <circle r="16" fill="none"></circle>
      <path d=${r}></path>
      <path d=${r} transform="rotate(120)"></path>
      <path d=${r} transform="rotate(240)"></path>
      <circle r="3"></circle>
    </g>
  </g>`}function ri(e,t,i,r,n){const a=e+i/2,s=t+r/2;let o;if(n.error)o=Z`<path d="M${a} ${s-13} L${a+14} ${s+11} L${a-14} ${s+11} Z" fill="#e53935"></path>
      <rect x=${a-1.5} y=${s-5} width="3" height="9" fill="#fff"></rect>
      <rect x=${a-1.5} y=${s+6} width="3" height="3" fill="#fff"></rect>`;else if(n.paused)o=Z`<rect x=${a-9} y=${s-11} width="6" height="22" rx="1.5" fill=${Qt}></rect>
      <rect x=${a+3} y=${s-11} width="6" height="22" rx="1.5" fill=${Qt}></rect>`;else{const e=.28*Math.min(i,r);o=Z`<g class="a-glyph" transform="translate(${a} ${s})">
      <path d="M0 ${-e} L${.87*e} ${-e/2} L${.87*e} ${e/2} L0 ${e} L${.87*-e} ${e/2} L${.87*-e} ${-e/2} Z"></path>
      <path d="M${.87*-e} ${-e/2} L0 0 L${.87*e} ${-e/2} M0 0 L0 ${e}"></path>
    </g>`}return Z`<rect x=${e} y=${t} width=${i} height=${r} rx="5" class="a-screen"></rect>${o}`}function ni(e,t,i,r,n){const a=n+(void 0===i.percent?100:Math.min(100,Math.max(0,i.percent)))/100*(r-n),s=i.loaded?i.colour:void 0;return Z`<g>
    <circle cx=${e} cy=${t} r=${r} class="a-reel-rim"></circle>
    <circle cx=${e} cy=${t} r=${a} class=${s?"a-reel":"a-reel empty"} style=${s?`fill:${s}`:""}></circle>
    <circle cx=${e} cy=${t} r=${n} class="a-hole a-line"></circle>
    ${i.feeding?Z`<circle cx=${e} cy=${t} r=${r+4} class="a-feeding"></circle>`:K}
  </g>`}function ai(e,t){if(t.height<=.5)return K;const i=e.tipColour??"var(--ac-accent)",r=function(e){const t=e?nt(e):void 0;return t&&(.2126*t[0]+.7152*t[1]+.0722*t[2])/255>.55?"#1b1b1b":"#ffffff"}(e.tipColour?.startsWith("#")?e.tipColour:void 0),n=t.hanging?1:-1,a=t.hanging?t.base:t.base-t.height;if(e.previewUrl){const n=150,s=t.hanging?t.base:t.base-Kt,o=t.hanging?`translate(0 ${2*t.base+Kt}) scale(1 -1)`:"";return Z`<defs>
        <mask id="mask-${e.uid}" style="mask-type:alpha" maskUnits="userSpaceOnUse"
          x=${t.cx-n/2} y=${s} width=${n} height=${Kt}>
          <image href=${e.previewUrl} x=${t.cx-n/2} y=${s}
            width=${n} height=${Kt} preserveAspectRatio="xMidYMax meet" transform=${o}></image>
        </mask>
        <clipPath id="reveal-${e.uid}"><rect x=${t.cx-n/2-4} y=${a} width=${n+8} height=${t.height}></rect></clipPath>
        <filter id="halo-${e.uid}" x="-10%" y="-10%" width="120%" height="120%">
          <feMorphology in="SourceAlpha" operator="dilate" radius="1.2" result="grown"></feMorphology>
          <feFlood flood-color=${r} flood-opacity="0.8"></feFlood>
          <feComposite in2="grown" operator="in" result="ring"></feComposite>
          <feMerge><feMergeNode in="ring"></feMergeNode><feMergeNode in="SourceGraphic"></feMergeNode></feMerge>
        </filter>
      </defs>
      <g clip-path="url(#reveal-${e.uid})"><g filter="url(#halo-${e.uid})">
        <rect x=${t.cx-n/2} y=${s} width=${n} height=${Kt} style="fill:${i}" mask="url(#mask-${e.uid})"></rect>
      </g></g>`}const s=e=>90-26*e/Kt,o=s(t.height),l=t.base+n*t.height,c=[[t.cx-45,t.base],[t.cx+45,t.base],[t.cx+o/2,l],[t.cx-o/2,l]].map(e=>e.join(",")).join(" "),d=[];for(let e=7;e<t.height;e+=7){const i=s(e),a=t.base+n*e;d.push(Z`<line x1=${t.cx-i/2} x2=${t.cx+i/2} y1=${a} y2=${a} class="a-layer" style="stroke:${r}"></line>`)}return Z`<polygon points=${c} style="fill:${i}" class="a-part"></polygon>${d}`}function si(e,t,i,r,n){return Z`
    <rect x=${t} y=${i} width=${r} height="4" rx="2" class=${e.lightOn?"a-led on":"a-led"}></rect>
    ${e.lightOn&&!e.cameraInChamber?Z`<defs><linearGradient id="wash-${e.uid}" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stop-color=${ei} stop-opacity="0.28"></stop>
            <stop offset="1" stop-color=${ei} stop-opacity="0"></stop>
          </linearGradient></defs>
          <rect x=${n.x} y=${i+4} width=${n.w} height=${n.h-(i+4-n.y)} fill="url(#wash-${e.uid})"></rect>`:K}`}function oi(e,t){return void 0===e.progress||!Number.isFinite(e.progress)||e.progress<.5?0:Math.min(100,e.progress)/100*t}function li(e,t,i,r,n,a){const s=e.cameraInChamber?0:oi(e,Kt),o=t.chamber.y+12,l=e.cameraInChamber?o:Math.max(o,i-s-42),c=e.printing&&!e.paused&&!e.cameraInChamber;return Z`
    ${a?Z`<rect x=${t.chamber.x-10} y=${l+10} width=${t.chamber.w+20} height="8" rx="3" class="a-rail-bar"></rect>`:Z`<line x1=${t.chamber.x} x2=${t.chamber.x+t.chamber.w} y1=${l+14} y2=${l+14} class="a-rail"></line>`}
    <rect x=${r} y=${i} width=${n} height="6" rx="2" class="a-plate"></rect>
    ${function(e,t,i,r){return e.bedHeat<=0||e.cameraInChamber?K:Z`<rect x=${t} y=${i} width=${r} height="5" rx="2" style="fill:${ti(e.bedHeat)};opacity:${.3+.7*e.bedHeat}"></rect>`}(e,r,i+6,n)}
    ${e.cameraInChamber?K:ai(e,{cx:240,base:i,height:s,hanging:!1})}
    ${function(e,t,i,r){const n=e.nozzleHeat>0?ti(e.nozzleHeat):void 0;return Z`<g transform="translate(${t} ${i})"><g class=${r?"sweep":""}>
    <rect x="-22" y="0" width="44" height="30" rx="5" class="a-chassis solid"></rect>
    <path d="M-7 30 L7 30 L2 39 L-2 39 Z" class="a-nozzle"></path>
    ${n?Z`<circle cx="0" cy="39" r="6" style="fill:${n};opacity:${.35+.65*e.nozzleHeat}" class="a-glow"></circle>`:K}
  </g></g>`}(e,240,l,c)}`}function ci(e,t){const i="enclosed"===e.body?function(e,t){const i=t.y0,r=t.chamber,n=`M80 ${i+14} a14 14 0 0 1 14 -14 H386 a14 14 0 0 1 14 14 V${i+306} a14 14 0 0 1 -14 14 H94 a14 14 0 0 1 -14 -14 Z\n    M${r.x} ${r.y} V${r.y+r.h} H${r.x+r.w} V${r.y} Z`;return Z`
    ${e.cameraInChamber?K:Z`<rect x=${r.x} y=${r.y} width=${r.w} height=${r.h} class="a-hole"></rect>`}
    ${li(e,t,i+Wt,120,240,!1)}
    ${si(e,110,r.y+2,260,r)}
    <path d=${n} fill-rule="evenodd" class="a-chassis"></path>
    <line x1="100" x2="380" y1=${i+244} y2=${i+244} class="a-rail"></line>
    ${ri(110,i+254,80,50,e)}
    <g class="a-vents">${[0,1,2,3].map(e=>Z`<line x1=${220+22*e} x2=${220+22*e} y1=${i+262} y2=${i+296}></line>`)}</g>
    ${ii(350,i+279,e.fanOn)}`}(e,t):"bedslinger"===e.body?function(e,t){const i=t.y0,r=t.chamber,n=i+Yt;return Z`
    ${li(e,t,n,140,200,!0)}
    <rect x="150" y=${n+6} width="180" height=${i+262-n-6} class="a-rail-bar"></rect>
    <rect x="96" y=${i+10} width="14" height="252" rx="4" class="a-chassis solid"></rect>
    <rect x="370" y=${i+10} width="14" height="252" rx="4" class="a-chassis solid"></rect>
    <rect x="90" y=${i+6} width="300" height="16" rx="5" class="a-chassis solid"></rect>
    ${si(e,116,i+24,248,r)}
    <rect x="80" y=${i+262} width="320" height="58" rx="10" class="a-chassis"></rect>
    ${ri(98,i+272,70,38,e)}
    ${ii(355,i+291,e.fanOn)}`}(e,t):"resin"===e.body?function(e,t){const i=t.y0,r=t.chamber,n=i+Xt,a=e.cameraInChamber?0:oi(e,106),s=e.cameraInChamber?r.y+20:n-14-a;return Z`
    ${e.cameraInChamber?K:Z`<rect x=${r.x} y=${r.y} width=${r.w} height=${r.h} class="a-hole"></rect>`}
    <rect x="322" y=${r.y+6} width="10" height=${n-r.y-6} class="a-rail-bar"></rect>
    <path d="M300 ${s+4} H327" class="a-rail"></path>
    <rect x="170" y=${s} width="140" height="10" rx="2" class="a-chassis solid"></rect>
    ${e.cameraInChamber?K:ai(e,{cx:240,base:s+10,height:a>0?n-s-10:0,hanging:!0})}
    <rect x="140" y=${n} width="200" height="16" rx="3" class="a-plate"></rect>
    ${si(e,140,r.y-4,200,r)}
    <rect x="120" y=${i+20} width="240" height=${n-i-20} rx="10" class="a-lid"></rect>
    <rect x="110" y=${i+220} width="260" height="100" rx="10" class="a-chassis"></rect>
    ${ri(130,i+246,76,48,e)}
    ${ii(330,i+270,e.fanOn)}`}(e,t):function(e,t){const i=t.y0,r=t.chamber;return Z`
    ${e.cameraInChamber?K:Z`<rect x=${r.x} y=${r.y} width=${r.w} height=${r.h} class="a-hole"></rect>`}
    ${li(e,t,i+Jt,150,180,!1)}
    ${si(e,120,i+18,240,r)}
    <path d="M100 ${i+16} a6 6 0 0 1 6 -6 H374 a6 6 0 0 1 6 6 V${i+304} a6 6 0 0 1 -6 6 H106 a6 6 0 0 1 -6 -6 Z
      M${r.x} ${r.y} V${r.y+r.h} H${r.x+r.w} V${r.y} Z" fill-rule="evenodd" class="a-chassis"></path>
    ${ri(118,i+266,60,34,e)}
    ${ii(348,i+283,e.fanOn)}`}(e,t),r="resin"===e.body?K:e.ace.length?function(e,t){const i=[];return e.ace.forEach((r,n)=>{const a=`M370 ${t-84*(n+1)+6+36} H${418+12*n} V${t+22} H392`;i.push(Z`<path d=${a} class=${r.feeding?"a-tube feeding":"a-tube"}
      style=${r.feeding&&e.tipColour?`stroke:${e.tipColour}`:""}></path>`)}),e.ace.forEach((e,r)=>{const n=t-84*(r+1)+6;i.push(Z`<rect x="110" y=${n} width="260" height="72" rx="10" class="a-chassis"></rect>`),e.reels.slice(0,4).forEach((e,t)=>i.push(ni(110+260*(t+.5)/4,n+36,e,26,9)));for(let t=e.reels.length;t<4;t++)i.push(ni(110+260*(t+.5)/4,n+36,{loaded:!1,feeding:!1},26,9))}),i}(e,t.y0):function(e,t){const i=t+80;return Z`<g>
    <path d="M40 ${i-30} C 40 ${t-22}, 120 ${t-22}, 132 ${t+8}" class="a-tube feeding"
      style=${e.tipColour?`stroke:${e.tipColour}`:""}></path>
    <path d="M80 ${i} H40" class="a-rail"></path>
    ${ni(40,i,{loaded:!0,feeding:!1,colour:e.tipColour??"var(--ac-accent)"},30,10)}
  </g>`}(e,t.y0);return Z`<svg class="art" viewBox="0 0 ${t.width} ${t.height}" aria-hidden="true" focusable="false"
      preserveAspectRatio="xMidYMid meet">
    ${r}
    ${i}
  </svg>`}const di=s`
  .art {
    display: block;
    width: 100%;
    height: 100%;
    pointer-events: none;
    overflow: visible;
  }
  .a-chassis {
    fill: color-mix(in srgb, var(--primary-text-color) 9%, var(--ac-surface));
    stroke: var(--primary-text-color);
    stroke-width: 2;
  }
  .a-chassis.solid {
    fill: color-mix(in srgb, var(--primary-text-color) 22%, var(--ac-surface));
  }
  .a-lid {
    fill: color-mix(in srgb, var(--ac-accent) 10%, transparent);
    stroke: var(--primary-text-color);
    stroke-width: 2;
  }
  .a-hole {
    fill: var(--ac-surface);
  }
  .a-line {
    stroke: var(--primary-text-color);
    stroke-width: 1.5;
  }
  .a-rail {
    stroke: var(--ac-muted);
    stroke-width: 3;
    stroke-linecap: round;
    fill: none;
  }
  .a-rail-bar {
    fill: var(--ac-muted);
    opacity: 0.7;
  }
  .a-plate {
    fill: var(--ac-divider);
    stroke: var(--ac-muted);
    stroke-width: 1;
  }
  .a-nozzle {
    fill: var(--primary-text-color);
  }
  .a-vents line {
    stroke: var(--ac-muted);
    stroke-width: 3;
    stroke-linecap: round;
    opacity: 0.6;
  }
  .a-screen {
    fill: var(--ac-surface);
    stroke: var(--primary-text-color);
    stroke-width: 1.5;
  }
  .a-glyph path {
    fill: none;
    stroke: var(--ac-accent);
    stroke-width: 2;
    stroke-linejoin: round;
  }
  .a-fan path,
  .a-fan g > circle:not([fill]) {
    fill: var(--primary-text-color);
  }
  .a-fan {
    opacity: 0.35;
  }
  .a-fan.on {
    opacity: 1;
  }
  .a-fan .spin {
    transform-box: fill-box;
    transform-origin: center;
    animation: ac-spin 1s linear infinite;
  }
  .a-led {
    fill: ${a(ei)};
    opacity: 0.25;
  }
  .a-led.on {
    opacity: 1;
    filter: drop-shadow(0 0 4px ${a(ei)});
  }
  .a-reel-rim {
    fill: var(--ac-surface);
    stroke: var(--ac-muted);
    stroke-width: 1.5;
  }
  .a-reel {
    stroke: color-mix(in srgb, var(--primary-text-color) 35%, transparent);
    stroke-width: 1;
  }
  .a-reel.empty {
    fill: var(--ac-surface-2);
  }
  .a-feeding {
    fill: none;
    stroke: var(--ac-accent);
    stroke-width: 3;
  }
  .a-tube {
    fill: none;
    stroke: var(--ac-muted);
    stroke-width: 3;
    stroke-linecap: round;
    stroke-linejoin: round;
    opacity: 0.5;
  }
  .a-tube.feeding {
    stroke: var(--ac-accent);
    stroke-width: 4;
    opacity: 1;
  }
  .a-part {
    stroke: none;
  }
  .a-layer {
    stroke-width: 1;
    opacity: 0.25;
  }
  .sweep {
    animation: ac-sweep 4.5s ease-in-out infinite alternate;
  }
  @keyframes ac-sweep {
    from {
      transform: translateX(-85px);
    }
    to {
      transform: translateX(85px);
    }
  }
  @keyframes ac-spin {
    to {
      transform: rotate(360deg);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .sweep,
    .a-fan .spin {
      animation: none;
    }
  }
`;let pi;class ui extends ce{constructor(){super(...arguments),this.available=!0,this.live=!1,this.player="loading"}connectedCallback(){super.connectedCallback(),(customElements.get("ha-camera-stream")?Promise.resolve(!0):(pi??=(async()=>{try{const e=await(window.loadCardHelpers?.());e?.importMoreInfoControl?.("camera")}catch{}await Promise.race([customElements.whenDefined("ha-camera-stream"),new Promise(e=>setTimeout(e,1e4))]);const e=void 0!==customElements.get("ha-camera-stream");return e||(pi=void 0),e})(),pi)).then(e=>this.player=e?"ready":"failed")}render(){const e=e=>Re(this.hass?.language,`card.media_view.${e}`),t=this.entityId?this.hass?.states[this.entityId]:void 0;return this.available&&t&&"unavailable"!==t.state?"failed"===this.player?R`<div class="msg">${e("player_unavailable")}</div>`:"loading"===this.player?R`<div class="msg">${e("starting")}</div>`:R`<ha-camera-stream
        .hass=${this.hass}
        .stateObj=${t}
        .muted=${!0}
        .controls=${!1}
        .allowExoPlayer=${!0}
        .fitMode=${"contain"}
      ></ha-camera-stream>
      ${this.live?R`<span class="live">${e("live")}</span>`:K}`:R`<div class="msg">${e("camera_unavailable")}</div>`}}ui.properties={hass:{attribute:!1},entityId:{type:String},available:{type:Boolean},live:{type:Boolean},player:{state:!0}},ui.styles=s`
    :host {
      position: relative;
      display: block;
      width: 100%;
      height: 100%;
      background: #000;
      overflow: hidden;
    }
    ha-camera-stream {
      display: block;
      width: 100%;
      height: 100%;
      --video-max-height: 100%;
    }
    .msg {
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 12px;
      color: #eee;
      font-size: 14px;
    }
    .live {
      position: absolute;
      top: 8px;
      right: 8px;
      background: #d32f2f;
      color: #fff;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.06em;
      padding: 2px 6px;
      border-radius: 4px;
    }
  `,fe("anycubic-camera",ui);let hi=0;function mi(e){return e.replace(/([?&])token=[^&]*&?/,"$1").replace(/[?&]$/,"")}class gi extends ce{constructor(){super(...arguments),this.preview=!1,this.failed=new Set,this.uid="ac"+ ++hi}get noCamera(){return this.preview||!!this.config?.noCamera}previewUrl(){const e=this.printer?.entity("job_image_url","image");if(!e||"unavailable"===e.state)return;const t=e.attributes.entity_picture;if("string"==typeof t&&t)return t;const i=e.attributes.access_token;return"string"==typeof i?`/api/image_proxy/${e.entity_id}?token=${i}`:void 0}usablePreview(){const e=this.previewUrl();return e&&!this.failed.has(mi(e))?e:void 0}willUpdate(e){if(!e.has("hass")&&!e.has("printer"))return;const t=this.previewUrl();if(!t||"undefined"==typeof Image)return;const i=mi(t);if(this.failed.has(i)||this.probing===i)return;this.probing=i;const r=new Image;r.onerror=()=>this.markFailed(t),r.src=t}markFailed(e){const t=mi(e);this.failed.has(t)||(this.failed=new Set(this.failed).add(t))}tabs(){const e=this.printer,t=e?.camera(this.config?.cameraEntityId),i=!!t&&!this.noCamera,r=!!this.usablePreview(),n=[];return i&&n.push("camera"),r&&n.push("preview"),n.push("printer"),r&&i&&n.push("printer_model"),n}current(e){const t=this.config?.mediaView??"auto";let i,r=!1;return this.tapped?(i=this.tapped,r=!0):"auto"!==t&&"none"!==t?(i=t,r=!0):i=e.includes("preview")?"preview":"printer",e.includes(i)?{tab:i,explicit:r}:{tab:"printer",explicit:!1}}artModel(e,t){const i=this.printer,r=this.config,{body:n,minAce:a}=function(e,t){switch(e){case"kobra_s1":return{body:"enclosed",minAce:0};case"kobra_s1_combo":return{body:"enclosed",minAce:1};case"kobra_3":return{body:"bedslinger",minAce:0};case"resin":return{body:"resin",minAce:0};case"fdm":return{body:"generic",minAce:0};default:return{body:qt(t),minAce:0}}}(r.printerArt,i.device?.model||i.name),s="resin"===n?0:Math.max(function(e){return e.aceActive(1)?2:e.aceActive(0)?1:0}(i),a),o=[Ut(i,0),Ut(i,1)],l=o.some(e=>e.loadedSlot)?Ft(o):void 0,c=[];for(let e=0;e<s;e++){const t=o[e];c.push({feeding:l?.unit===e,reels:(t?.active?t.slots:[]).map(t=>({colour:t.colour,percent:t.percent,loaded:t.loaded,feeding:l?.unit===e&&l.slot===t.slot}))})}const d=i.camera(r.cameraEntityId),p="printer"===e&&t&&!!d?.available&&!this.noCamera,u=pt(i);return{units:s,model:{uid:this.uid,body:n,ace:c,tipColour:Rt(o.filter(e=>e.active)),progress:i.num("job_progress"),printing:mt(i),paused:!0===i.isOn("job_is_paused"),error:ft(u),fanOn:(i.num("fan_speed_pct")??0)>0,lightOn:"on"===i.value("printer_light","light"),nozzleHeat:lt(i.num("curr_nozzle_temp"),i.num("target_nozzle_temp")),bedHeat:lt(i.num("curr_hotbed_temp"),i.num("target_hotbed_temp")),previewUrl:this.usablePreview(),cameraInChamber:p}}}renderArtSurface(e,t){const{model:i,units:r}=this.artModel(e,t),n=function(e,t){const i=30+84*("resin"===e?0:t),r=Gt[e];return{width:480,height:i+330+6,y0:i,chamber:{...r,y:r.y+i}}}(i.body,r),a=n.chamber,s=(e,t)=>e/t*100+"%",o=this.printer?.camera(this.config?.cameraEntityId);return R`<div class="art-wrap">
      <div class="art-box" style="--ratio: ${n.width/n.height}">
        ${i.cameraInChamber&&o?R`<div
              class="chamber"
              style="left:${s(a.x,n.width)};top:${s(a.y,n.height)};width:${s(a.w,n.width)};height:${s(a.h,n.height)}"
            >
              <anycubic-camera .hass=${this.hass} .entityId=${o.entityId} .available=${o.available} .live=${o.isCloud}></anycubic-camera>
            </div>`:K}
        ${ci(i,n)}
      </div>
    </div>`}render(){if(!this.config||"none"===this.config.mediaView||!this.printer)return K;const e=e=>Re(this.hass?.language,`card.media_view.${e}`),t=this.tabs(),{tab:i,explicit:r}=this.current(t),n="printer"===i||"printer_model"===i;let a;if("camera"===i){const e=this.printer.camera(this.config.cameraEntityId);a=R`<anycubic-camera .hass=${this.hass} .entityId=${e.entityId} .available=${e.available} .live=${e.isCloud}></anycubic-camera>`}else if("preview"===i){const t=this.usablePreview();a=R`<img class="preview-img" src=${t} alt=${e("preview_alt")} @error=${()=>this.markFailed(t)} />`}else a=this.renderArtSurface(i,r);const s={camera:"M4,4H7L9,2H15L17,4H20A2,2 0 0,1 22,6V18A2,2 0 0,1 20,20H4A2,2 0 0,1 2,18V6A2,2 0 0,1 4,4M12,7A5,5 0 0,0 7,12A5,5 0 0,0 12,17A5,5 0 0,0 17,12A5,5 0 0,0 12,7M12,9A3,3 0 0,1 15,12A3,3 0 0,1 12,15A3,3 0 0,1 9,12A3,3 0 0,1 12,9Z",preview:"M8.5,13.5L11,16.5L14.5,12L19,18H5M21,19V5C21,3.89 20.1,3 19,3H5A2,2 0 0,0 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19Z",printer:_e,printer_model:"M7,2H17V8H19V13H16.5L13,17H11L7.5,13H5V8H7V2M10,22H2V20H10A1,1 0 0,0 11,19V18H13V19A3,3 0 0,1 10,22Z"};return R`<div class="frame ${n?"art":""} ${t.length>1?"":"single"}">
      ${a}
      ${t.length>1?R`<div class="tabs">
            ${t.map(t=>R`<button
                title=${e(`tabs.${t}`)}
                aria-label=${e(`tabs.${t}`)}
                aria-pressed=${t===i?"true":"false"}
                @click=${()=>this.tapped=t}
              >
                ${Ke(s[t],20)}
              </button>`)}
          </div>`:K}
    </div>`}}gi.properties={hass:{attribute:!1},printer:{attribute:!1},config:{attribute:!1},preview:{type:Boolean},tapped:{state:!0},failed:{state:!0}},gi.styles=[Ge,di,s`
      :host {
        display: block;
      }
      .frame {
        position: relative;
        aspect-ratio: 16 / 9;
        border-radius: var(--ac-radius);
        overflow: hidden;
        background: #000;
      }
      .frame.art {
        aspect-ratio: 4 / 3;
        background: transparent;
      }
      .preview-img {
        width: 100%;
        height: 100%;
        object-fit: contain;
        display: block;
        background: var(--ac-surface-2);
      }
      .art-wrap {
        position: absolute;
        inset: 0 0 44px 0;
        container-type: size;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .frame.single .art-wrap {
        inset: 0;
      }
      .art-box {
        position: relative;
        width: min(100cqw, calc(100cqh * var(--ratio)));
        height: min(100cqh, calc(100cqw / var(--ratio)));
      }
      .chamber {
        position: absolute;
        overflow: hidden;
        background: #000;
      }
      .art-box .art {
        position: absolute;
        inset: 0;
      }
      .tabs {
        position: absolute;
        left: 8px;
        bottom: 8px;
        display: flex;
        gap: 4px;
        padding: 3px;
        border-radius: 22px;
        background: rgba(0, 0, 0, 0.45);
      }
      .frame.art .tabs {
        background: rgba(0, 0, 0, 0.72);
      }
      .tabs button {
        width: 34px;
        height: 34px;
        border-radius: 50%;
        border: none;
        background: transparent;
        color: rgba(255, 255, 255, 0.85);
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .tabs button[aria-pressed="true"] {
        background: rgba(255, 255, 255, 0.92);
        color: #111;
      }
      .tabs button:focus-visible {
        outline: 2px solid #fff;
      }
    `],fe("anycubic-hero",gi);class _i extends ce{constructor(){super(...arguments),this.preview=!1,this.defaults=Ht,this.raw={},this.revealed=!1,this.pending=new Set,this.config=Nt({}),this.printer=new ze(void 0,void 0),this.ticks=new Map,this.closeDialog=()=>{this.dialog=void 0}}setConfig(e){this.raw=e&&"object"==typeof e?{...e}:{}}set cardConfig(e){this.setConfig(e)}getCardSize(){return"none"===this.config.mediaView?4:8}getGridOptions(){return{columns:12,min_columns:6,rows:"auto"}}static getConfigElement(){return document.createElement("anycubic-card-editor")}static getStubConfig(e){const t=we(e)[0];return t?{printer_id:t.id}:{}}connectedCallback(){super.connectedCallback(),this.timer=window.setInterval(()=>{_t(this.printer)&&this.requestUpdate()},1e3)}disconnectedCallback(){window.clearInterval(this.timer),super.disconnectedCallback()}willUpdate(e){(e.has("raw")||e.has("defaults"))&&(this.config=Nt(this.raw,this.defaults)),(e.has("hass")||e.has("raw"))&&(this.printer=new ze(this.hass,this.config.printer_id))}t(e,t){return Re(this.hass?.language,e,t)}get loc(){return Me(this.hass)}async act(e,t){if(!this.pending.has(e)){this.pending=new Set(this.pending).add(e);try{await t()}catch(e){console.error("anycubic-card:",e)}finally{const t=new Set(this.pending);t.delete(e),this.pending=t}}}ticking(e,t){const i=this.printer.entity(e),r=function(e){if(null==e)return;const t=String(e).trim();if(""===t)return;const i=Number(t);if(Number.isFinite(i))return Math.max(0,60*i);const r=/^(?:(\d+)\s+days?,\s*)?(\d+):(\d{1,2}):(\d{1,2}(?:\.\d+)?)$/.exec(t);if(!r)return;const[,n,a,s,o]=r;return 86400*Number(n??0)+3600*Number(a)+60*Number(s)+Math.floor(Number(o))}(i&&"unavailable"!==i.state&&"unknown"!==i.state?i.state:void 0);if(!i||void 0===r)return;const n=`${i.state}|${i.last_updated}`;let a=this.ticks.get(e);if(a&&a.sig===n||(a={sig:n,base:r,at:Date.now()},this.ticks.set(e,a)),!_t(this.printer))return a.base=r,a.at=Date.now(),r;const s=(Date.now()-a.at)/1e3;return Math.max(0,a.base+t*s)}temp(e){const t=this.printer.entity(e),i=t?.attributes.unit_of_measurement;return function(e,t,i,r,n){if(void 0===e||!Number.isFinite(e))return Ve;const a=function(e,t,i){return(t&&/f/i.test(t)?"F":"C")===i?e:"F"===i?9*e/5+32:5*(e-32)/9}(e,t,i);return`${r?De(Math.round(a),n):De(a,n,2)}°${i}`}(this.printer.num(e),i,this.config.temperatureUnit,this.config.round,this.loc)}plain(e,t=""){const i=this.printer.value(e);return void 0===i?Ve:`${i}${t}`}numeric(e,t=""){const i=this.printer.value(e);return void 0===i?Ve:`${je(i,this.loc)}${t}`}statValue(e){const t=this.printer,i=this.config,r=this.hass?.language;switch(e){case"Status":{const e=function(e){return dt(e.entity("job_state")?.state,void 0,e.entity("current_status")?.state)}(t);return qe(this.hass,ut(t,e),e)}case"Online":{const e=t.isOn("printer_online");return void 0===e?Ve:this.t(e?"common.values.online":"common.values.offline")}case"Availability":{const e=t.value("current_status");return void 0===e?Ve:qe(this.hass,t.entity("current_status"),e)}case"Project":return this.plain("job_name");case"Layer":return this.numeric("job_current_layer");case"ETA":{const e=function(e,t,i=Date.now()){if(e){const t=Date.parse(e);if(Number.isFinite(t))return new Date(t)}if(void 0!==t&&Number.isFinite(t))return new Date(i+1e3*Math.max(0,t))}(t.value("job_eta"),this.ticking("job_time_remaining",-1));return Te(e,i.use_24hr,i.round,r)}case"Elapsed":return Pe(this.ticking("job_time_elapsed",1),i.round,this.loc);case"Remaining":return Pe(this.ticking("job_time_remaining",-1),i.round,this.loc);case"Hotend":return this.temp("curr_nozzle_temp");case"Bed":return this.temp("curr_hotbed_temp");case"T Hotend":return this.temp("target_nozzle_temp");case"T Bed":return this.temp("target_hotbed_temp");case"Speed Mode":{const e=t.attr("job_speed_mode","available_modes"),i=t.attr("job_speed_mode","print_speed_mode_code"),r=Array.isArray(e)?e.find(e=>e.mode===i):void 0;return r?.description??t.value("job_speed_mode")??this.t("common.messages.unknown")}case"Fan Speed":return this.numeric("fan_speed_pct","%");case"Dry Status":{const e=t.isOn("dry_status_is_drying");return void 0===e?Ve:this.t(e?"common.values.drying":"common.values.not_drying")}case"Dry Time":{const e=t.num("dry_status_remaining_time"),i=function(e,t){if(void 0!==e&&void 0!==t&&t>0)return Ne((t-e)/t*100)}(e,t.num("dry_status_total_duration"));return void 0===e?Ve:R`<span class="dry-time">
          <span>${De(Math.round(e),this.loc)} ${this.t("common.values.minutes")}</span>
          ${void 0===i?K:R`<span class="bar small"><span style="width:${i}%"></span></span>`}
        </span>`}case"On Time":return this.numeric("job_on_time"," s");case"Off Time":return this.numeric("job_off_time"," s");case"Bottom Time":return this.numeric("job_bottom_time"," s");case"Model Height":return this.numeric("job_model_height"," mm");case"Bottom Layers":return this.numeric("job_bottom_layers",` ${this.t("common.values.layers")}`);case"Z Up Height":return this.numeric("job_z_up_height"," mm");case"Z Up Speed":return this.numeric("job_z_up_speed");case"Z Down Speed":return this.numeric("job_z_down_speed");default:return Ve}}renderStats(){const e=this.config.monitoredStats??[];return e.length?R`<dl class="stats">
      ${e.map(e=>R`<div class="stat">
          <dt>${this.t(`card.monitored_stats.${e}`)}</dt>
          <dd>${this.statValue(e)}</dd>
        </div>`)}
    </dl>`:K}renderProgress(){const e=this.printer,t=e.num("job_progress");if(void 0===t||t<0)return K;const i=Ne(t),r=(n=i,a=this.config.round,s=this.loc,void 0!==n&&Number.isFinite(n)?a?`${De(Math.round(n),s)}%`:`${De(n,s,2,0)}%`:Ve);var n,a,s;const o=e.value("job_current_layer"),l=e.value("job_total_layers"),c=void 0===o?void 0:je(o,this.loc),d=void 0===l?void 0:je(l,this.loc);return R`<div class="progress">
      <div class="progress-line">
        <span class="pct">${r}</span>
        ${void 0!==c&&void 0!==d?R`<span class="muted">${this.t("card.progress.layer",{current:c,total:d})}</span>`:K}
      </div>
      <div
        class="bar"
        role="progressbar"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow=${Math.round(i)}
      >
        <span style="width:${i}%"></span>
      </div>
    </div>`}renderHeader(e,t){const i=this.config,r=i.lightEntityId?this.hass?.states[i.lightEntityId]:void 0,n="on"===r?.state;return R`<div class="header">
      <button
        class="title"
        aria-expanded=${t?"true":"false"}
        title=${this.t("card.buttons.toggle_body")}
        @click=${()=>this.revealed=!this.revealed}
      >
        <span class="dot"></span>
        <span class="names">
          <span class="name">${this.printer.name??this.t("card.fallback_name")}</span>
          <span class="state">${qe(this.hass,ut(this.printer,e),e)}</span>
        </span>
      </button>
      ${i.lightEntityId?R`<button
            class="icon-btn ${n?"on":""}"
            title=${this.t("card.buttons.light")}
            aria-label=${this.t("card.buttons.light")}
            aria-pressed=${n?"true":"false"}
            ?disabled=${this.pending.has("light")}
            @click=${()=>this.act("light",()=>et(this.hass,i.lightEntityId))}
          >
            ${Ke(n?"M12,6A6,6 0 0,1 18,12C18,14.22 16.79,16.16 15,17.2V19A1,1 0 0,1 14,20H10A1,1 0 0,1 9,19V17.2C7.21,16.16 6,14.22 6,12A6,6 0 0,1 12,6M14,21V22A1,1 0 0,1 13,23H11A1,1 0 0,1 10,22V21H14M20,11H23V13H20V11M1,11H4V13H1V11M13,1V4H11V1H13M4.92,3.5L7.05,5.64L5.63,7.05L3.5,4.93L4.92,3.5M16.95,5.63L19.07,3.5L20.5,4.93L18.37,7.05L16.95,5.63Z":"M12,2A7,7 0 0,1 19,9C19,11.38 17.81,13.47 16,14.74V17A1,1 0 0,1 15,18H9A1,1 0 0,1 8,17V14.74C6.19,13.47 5,11.38 5,9A7,7 0 0,1 12,2M9,21V20H15V21A1,1 0 0,1 14,22H10A1,1 0 0,1 9,21M12,4A5,5 0 0,0 7,9C7,11.05 8.23,12.81 10,13.58V16H14V13.58C15.77,12.81 17,11.05 17,9A5,5 0 0,0 12,4Z")}
          </button>`:K}
      ${i.powerEntityId?R`<button
            class="icon-btn"
            title=${this.t("card.buttons.power")}
            aria-label=${this.t("card.buttons.power")}
            ?disabled=${this.pending.has("power")}
            @click=${()=>this.act("power",()=>et(this.hass,i.powerEntityId))}
          >
            ${Ke("M16.56,5.44L15.11,6.89C16.84,7.94 18,9.83 18,12A6,6 0 0,1 12,18A6,6 0 0,1 6,12C6,9.83 7.16,7.94 8.88,6.88L7.44,5.44C5.36,6.88 4,9.28 4,12A8,8 0 0,0 12,20A8,8 0 0,0 20,12C20,9.28 18.64,6.88 16.56,5.44M13,3H11V13H13")}
          </button>`:K}
    </div>`}press(e){return()=>this.act(e,()=>Qe(this.hass,this.printer,e))}renderControls(){const e=this.printer,t=mt(e),i=gt(e),r=t||this.config.showSettingsButton;return t||r?R`<div class="controls">
      ${t?R`${i?R`<button class="btn" ?disabled=${!e.usable("resume_print","button")||this.pending.has("resume_print")} @click=${this.press("resume_print")}>
                  ${Ke(ge,18)} ${this.t("card.controls.resume")}
                </button>`:R`<button class="btn" ?disabled=${!e.usable("pause_print","button")||this.pending.has("pause_print")} @click=${this.press("pause_print")}>
                  ${Ke("M14,19H18V5H14M6,19H10V5H6V19Z",18)} ${this.t("card.controls.pause")}
                </button>`}
            <button
              class="btn danger"
              ?disabled=${!e.usable("cancel_print","button")||this.pending.has("cancel_print")}
              @click=${()=>this.dialog={kind:"cancel"}}
            >
              ${Ke("M18,18H6V6H18V18Z",18)} ${this.t("card.controls.cancel")}
            </button>`:K}
      ${r?R`<button class="btn" @click=${()=>this.dialog={kind:"settings"}}>
            ${Ke("M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z",18)} ${this.t("card.buttons.print_settings")}
          </button>`:K}
    </div>`:K}moveBtn(e,t,i,r=""){const n=this.printer;return R`<button
      class="pad-btn ${r}"
      title=${t}
      aria-label=${t}
      ?disabled=${!n.usable(e,"button")||this.pending.has(e)}
      @click=${this.press(e)}
    >
      ${i}
    </button>`}renderMovePad(){const e=this.printer,t=e=>this.t(`card.move.${e}`),i=e.entity("axis_step","select"),r=i&&"unavailable"!==i.state?i.attributes.options??[]:[],n=!0===e.isOn("axis_moving"),a=!0===e.isOn("axis_move_failed");return R`<div class="move">
      ${r.length?R`<div class="steps" role="group" aria-label=${t("step")}>
            ${r.map(t=>R`<button
                class="chip ${t===i?.state?"selected":""}"
                aria-pressed=${t===i?.state?"true":"false"}
                ?disabled=${this.pending.has("axis_step")}
                @click=${()=>this.act("axis_step",()=>async function(e,t,i,r){const n=t.id(i,"select");n&&await e.callService("select","select_option",{entity_id:n,option:r})}(this.hass,e,"axis_step",t))}
              >
                ${function(e,t){const i=/^([-+]?\d+(?:\.\d+)?)(?=$|\s)(.*)$/s.exec(e);return i?`${je(i[1],t)}${i[2]}`:e}(t,this.loc)}
              </button>`)}
          </div>`:K}
      <div class="pad">
        <div class="pad-col">
          ${this.moveBtn("axis_home_all",t("home_all"),Ke("M10,20V14H14V20H19V12H22L12,3L2,12H5V20H10Z"))}
          ${this.moveBtn("axis_motors_off",t("motors_off"),Ke("M3.78,2.5L21.5,20.22L20.23,21.5L18,19.27V20H10L8,18H5V15H3V18H1V10H3V13H5V10L6.87,8.14L2.5,3.77L3.78,2.5M20,9V12H18V8H12V6H15V4H7.82L22.82,19H23V9H20Z"))}
        </div>
        <div class="dial">
          ${this.moveBtn("axis_move_y_plus","Y+",R`${Ke(he,18)}<small>Y+</small>`,"q top")}
          ${this.moveBtn("axis_move_x_minus",t("x_minus"),R`${Ke("M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z",18)}<small>X−</small>`,"q left")}
          ${this.moveBtn("axis_move_x_plus",t("x_plus"),R`<small>X+</small>${Ke("M4,11V13H16L10.5,18.5L11.92,19.92L19.84,12L11.92,4.08L10.5,5.5L16,11H4Z",18)}`,"q right")}
          ${this.moveBtn("axis_move_y_minus",t("y_minus"),R`<small>Y−</small>${Ke(ue,18)}`,"q bottom")}
          ${this.moveBtn("axis_home_xy",t("home_xy"),R`${Ke(me,18)}<small>XY</small>`,"centre")}
        </div>
        <div class="pad-col">
          ${this.moveBtn("axis_move_z_plus",t("z_plus"),R`${Ke(he,18)}<small>Z</small>`)}
          ${this.moveBtn("axis_home_z",t("home_z"),R`${Ke(me,18)}<small>Z</small>`,"accent")}
          ${this.moveBtn("axis_move_z_minus",t("z_minus"),R`${Ke(ue,18)}<small>Z</small>`)}
        </div>
      </div>
      ${n?R`<p class="note" role="status">${t("moving")}</p>`:a?R`<p class="warn" role="status">${Ke(pe,18)} ${t("failed")}</p>`:K}
    </div>`}renderAceStrip(e){const t=this.printer,i=Ut(t,e),r=0===e?"multi_color_box_runout_refill":"secondary_multi_color_box_runout_refill",n=t.entity(r,"switch"),a="on"===n?.state;return R`<div class="ace">
      ${n?R`<button
            class="refill ${a?"on":""}"
            role="switch"
            aria-checked=${a?"true":"false"}
            ?disabled=${"unavailable"===n.state||this.pending.has(r)}
            @click=${()=>this.act(r,()=>async function(e,t,i){const r=t.id(i,"switch");r&&await e.callService("switch","toggle",{entity_id:r})}(this.hass,t,r))}
          >
            <span>${this.t("card.buttons.runout_refill")}</span>
            <span class="toggle"><span></span></span>
          </button>`:K}
      <div class="spools">
        ${i.slots.map(t=>R`<button
            class="spool ${i.loadedSlot===t.slot?"feeding":""}"
            title=${`${t.slot}: ${t.material??"---"}`}
            @click=${()=>this.dialog={kind:"spool",unit:e,slot:t}}
          >
            <span class="ring" style="background:${t.loaded&&t.colour?t.colour:"#9e9e9e"}"><span>${t.slot}</span></span>
            <span class="material">${t.loaded?t.material??"---":"---"}</span>
          </button>`)}
      </div>
      <button class="btn dry" @click=${()=>this.dialog={kind:"drying",unit:e}}>
        ${Ke("M7.95,3L6.53,5.19L7.95,7.4H7.94L5.95,10.5L4.22,9.6L5.64,7.39L4.22,5.19L6.22,2.09L7.95,3M13.95,2.89L12.53,5.1L13.95,7.3L13.94,7.31L11.95,10.4L10.22,9.5L11.64,7.3L10.22,5.1L12.22,2L13.95,2.89M20,2.89L18.56,5.1L20,7.3V7.31L18,10.4L16.25,9.5L17.67,7.3L16.25,5.1L18.25,2L20,2.89M2,22V14A2,2 0 0,1 4,12H20A2,2 0 0,1 22,14V22H20V20H4V22H2M6,14A1,1 0 0,0 5,15V17A1,1 0 0,0 6,18A1,1 0 0,0 7,17V15A1,1 0 0,0 6,14M10,14A1,1 0 0,0 9,15V17A1,1 0 0,0 10,18A1,1 0 0,0 11,17V15A1,1 0 0,0 10,14M14,14A1,1 0 0,0 13,15V17A1,1 0 0,0 14,18A1,1 0 0,0 15,17V15A1,1 0 0,0 14,14M18,14A1,1 0 0,0 17,15V17A1,1 0 0,0 18,18A1,1 0 0,0 19,17V15A1,1 0 0,0 18,14Z",18)} ${this.t("card.buttons.dry")}
      </button>
    </div>`}renderInsights(){const e=this.printer,t=this.loc,i=this.hass?.config?.currency,r=[],n=n=>{const a=e.num(n);void 0!==a&&r.push([n,Ie(a,t,i)])},a=i=>{const n=e.num(i);var a,s;void 0!==n&&r.push([i,(a=n,s=t,void 0!==a&&Number.isFinite(a)?`${De(Math.round(a),s)} g`:Ve)])};n("job_cost"),n("last_job_cost"),n("filament_cost_total"),a("job_filament_required"),a("job_filament_shortfall");const s=e.num("nozzle_wear_percent");void 0!==s&&r.push(["nozzle_wear_percent",Be(s,1,t)]),a("spool_inventory_remaining");const o=!0===e.isOn("job_filament_insufficient");return R`${o?R`<p class="warn">${Ke(pe,18)} ${this.t("card.insights.insufficient")}</p>`:K}
    ${r.length?R`<div class="insights">
          ${r.map(([e,t])=>R`<div class="tile">
              <span class="muted">${this.t(`card.insights.${e}`)}</span><strong>${t}</strong>
            </div>`)}
        </div>`:R`<p class="note">${this.t("card.insights.empty")}</p>`}`}renderSections(){const e=this.printer,t=[];return this.config.sections.includes("filament")&&e.aceActive(0)&&t.push({id:"filament",body:()=>R`${this.renderAceStrip(0)}${e.aceActive(1)?this.renderAceStrip(1):K}`}),this.config.sections.includes("insights")&&t.push({id:"insights",body:()=>this.renderInsights()}),t.length?R`<div class="sections">
      ${t.map(e=>{const t=this.openSection===e.id;return R`<section class=${t?"open":""}>
          <button
            class="section-head"
            aria-expanded=${t?"true":"false"}
            @click=${()=>this.openSection=t?void 0:e.id}
          >
            <span>${this.t(`card.sections.${e.id}`)}</span>${Ke("M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",20)}
          </button>
          ${t?R`<div class="section-body">${e.body()}</div>`:K}
        </section>`})}
    </div>`:K}renderDialogs(){const e=this.dialog;return R`
      <anycubic-print-settings
        .hass=${this.hass}
        .printer=${this.printer}
        .open=${"settings"===e?.kind}
        @dialog-closed=${this.closeDialog}
      ></anycubic-print-settings>
      <anycubic-spool-editor
        .hass=${this.hass}
        .printer=${this.printer}
        .open=${"spool"===e?.kind}
        .unit=${"spool"===e?.kind?e.unit:0}
        .spool=${"spool"===e?.kind?e.slot:void 0}
        .presets=${this.config.slotColors}
        @dialog-closed=${this.closeDialog}
      ></anycubic-spool-editor>
      <anycubic-drying
        .hass=${this.hass}
        .printer=${this.printer}
        .open=${"drying"===e?.kind}
        .unit=${"drying"===e?.kind?e.unit:0}
        @dialog-closed=${this.closeDialog}
      ></anycubic-drying>
      <anycubic-confirm
        .hass=${this.hass}
        .open=${"cancel"===e?.kind}
        .heading=${this.t("card.print_settings.confirm_heading")}
        .message=${this.t("card.controls.confirm_cancel")}
        @dialog-closed=${this.closeDialog}
        @confirmed=${()=>{this.dialog=void 0,this.press("cancel_print")()}}
      ></anycubic-confirm>
    `}render(){const e=this.config,t=this.printer,i=pt(t),r=mt(t),n=e.alwaysShow||r||this.revealed,a="none"!==e.mediaView;return R`<ha-card class="cat-${function(e){return["preheating","busy","moving"].includes(e)?"activity":ct.includes(e)?"printing":["operational","finished","available","idle","free"].includes(e)?"healthy":"problem"}(i)}">
      <div class="wrap" style="--hero-fr:${e.scaleFactor}fr">
        ${this.renderHeader(i,n)}
        <div class="body ${n?"open":""}" ?inert=${!n} aria-hidden=${n?"false":"true"}>
          <div class="body-inner">
            <div class="main ${e.vertical?"vertical":""} ${a?"":"no-hero"}">
              ${a?R`<anycubic-hero .hass=${this.hass} .printer=${t} .config=${e} .preview=${this.preview}></anycubic-hero>`:K}
              <div class="summary">${this.renderProgress()} ${this.renderStats()}</div>
            </div>
            ${e.showControls?this.renderControls():K} ${e.showMoveButtons?this.renderMovePad():K}
            ${this.renderSections()}
          </div>
        </div>
      </div>
      ${this.renderDialogs()}
    </ha-card>`}}function fi(e,t,i){const r=function(e,t){if(void 0!==e&&void 0!==t&&t>0)return Ne(e/t*100)}(e,t);if(void 0!==e&&void 0!==r&&e>0)return`${Pe(60*e,!0,i)} (${Be(r,2,i)})`}_i.properties={hass:{attribute:!1},preview:{type:Boolean},defaults:{attribute:!1},raw:{state:!0},revealed:{state:!0},openSection:{state:!0},dialog:{state:!0},pending:{state:!0}},_i.styles=[Ge,s`
      :host {
        display: block;
      }
      ha-card {
        display: block;
        height: 100%;
        overflow: hidden;
        color: var(--primary-text-color);
        --ac-status: var(--ac-problem);
      }
      ha-card.cat-activity {
        --ac-status: var(--ac-activity);
      }
      ha-card.cat-printing {
        --ac-status: var(--ac-printing);
      }
      ha-card.cat-healthy {
        --ac-status: var(--ac-healthy);
      }
      .wrap {
        container-type: inline-size;
        padding: 8px 16px 16px;
      }
      .header {
        display: flex;
        align-items: center;
        gap: 4px;
      }
      .title {
        flex: 1;
        min-width: 0;
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 6px 0;
        background: none;
        border: none;
        text-align: left;
        cursor: pointer;
      }
      .dot {
        width: 12px;
        height: 12px;
        flex: none;
        border-radius: 50%;
        background: var(--ac-status);
        box-shadow: 0 0 0 3px color-mix(in srgb, var(--ac-status) 25%, transparent);
      }
      .names {
        display: flex;
        flex-direction: column;
        min-width: 0;
      }
      .name {
        font-size: 18px;
        font-weight: 500;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .state {
        font-size: 13px;
        color: var(--ac-muted);
      }
      .body {
        display: grid;
        grid-template-rows: 0fr;
        opacity: 0;
        transition: grid-template-rows 250ms ease, opacity 250ms ease;
        pointer-events: none;
      }
      .body.open {
        grid-template-rows: 1fr;
        opacity: 1;
        pointer-events: auto;
      }
      .body-inner {
        min-height: 0;
        overflow: hidden;
      }
      @media (prefers-reduced-motion: reduce) {
        .body,
        .bar span {
          transition: none;
        }
      }
      .main {
        display: grid;
        gap: 16px;
        padding-top: 8px;
      }
      @container (min-width: 480px) {
        .main:not(.vertical):not(.no-hero) {
          grid-template-columns: var(--hero-fr) 1fr;
          align-items: center;
        }
      }
      .summary {
        min-width: 0;
      }
      .progress {
        margin-bottom: 8px;
      }
      .progress-line {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        gap: 8px;
        margin-bottom: 4px;
      }
      .pct {
        font-size: 22px;
        font-weight: 600;
      }
      .bar {
        height: 8px;
        border-radius: 4px;
        background: var(--ac-surface-2);
        overflow: hidden;
      }
      .bar span {
        display: block;
        height: 100%;
        background: var(--ac-status);
        border-radius: inherit;
        transition: width 600ms ease;
      }
      .bar.small {
        height: 5px;
        width: 100%;
        margin-top: 3px;
      }
      .bar.small span {
        background: var(--ac-accent);
      }
      .dry-time {
        display: inline-flex;
        flex-direction: column;
        align-items: flex-end;
        min-width: 80px;
      }
      .stats {
        margin: 0;
        display: flex;
        flex-direction: column;
        gap: 4px;
      }
      .stat {
        display: flex;
        justify-content: space-between;
        gap: 12px;
        padding: 3px 0;
        border-bottom: 1px solid color-mix(in srgb, var(--ac-divider) 60%, transparent);
      }
      .stat:last-child {
        border-bottom: none;
      }
      dt {
        font-weight: 600;
      }
      dd {
        margin: 0;
        text-align: right;
        overflow-wrap: anywhere;
      }
      .controls {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 16px;
      }
      .move {
        margin-top: 16px;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 12px;
      }
      .steps {
        display: flex;
        gap: 6px;
        flex-wrap: wrap;
        justify-content: center;
      }
      .pad {
        display: flex;
        align-items: center;
        gap: 16px;
      }
      .pad-col {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }
      .pad-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 2px;
        width: 48px;
        height: 44px;
        border-radius: 12px;
        border: 1px solid var(--ac-divider);
        background: var(--ac-surface-2);
        cursor: pointer;
        flex-direction: column;
        font-size: 11px;
      }
      .pad-btn small {
        font-size: 11px;
        line-height: 1;
      }
      .pad-btn.accent {
        background: var(--ac-accent);
        color: var(--text-primary-color, #fff);
        border-color: transparent;
      }
      .pad-btn[disabled] {
        opacity: 0.4;
        cursor: default;
      }
      .dial {
        position: relative;
        width: 168px;
        height: 168px;
        border-radius: 50%;
        background: var(--ac-surface-2);
        border: 1px solid var(--ac-divider);
      }
      .dial .pad-btn {
        position: absolute;
        background: transparent;
        border: none;
      }
      .dial .q.top {
        top: 6px;
        left: calc(50% - 24px);
      }
      .dial .q.bottom {
        bottom: 6px;
        left: calc(50% - 24px);
      }
      .dial .q.left {
        left: 6px;
        top: calc(50% - 22px);
        flex-direction: row;
      }
      .dial .q.right {
        right: 6px;
        top: calc(50% - 22px);
        flex-direction: row;
      }
      .dial .centre {
        top: calc(50% - 26px);
        left: calc(50% - 26px);
        width: 52px;
        height: 52px;
        border-radius: 50%;
        background: var(--ac-surface);
        border: 1px solid var(--ac-divider);
      }
      .dial .pad-btn:hover:not([disabled]) {
        color: var(--ac-accent);
      }
      @container (max-width: 360px) {
        .pad {
          gap: 8px;
        }
        .dial {
          width: 144px;
          height: 144px;
        }
        .pad-btn {
          width: 42px;
        }
      }
      .sections {
        margin-top: 16px;
        display: flex;
        flex-direction: column;
        gap: 8px;
      }
      section {
        border: 1px solid var(--ac-divider);
        border-radius: 10px;
        overflow: hidden;
      }
      .section-head {
        width: 100%;
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 12px;
        background: none;
        border: none;
        cursor: pointer;
        font-weight: 500;
      }
      .section-head .mdi {
        transition: transform 200ms ease;
      }
      section.open .section-head .mdi {
        transform: rotate(180deg);
      }
      .section-body {
        padding: 0 12px 12px;
      }
      .ace {
        display: flex;
        align-items: center;
        gap: 12px;
        flex-wrap: wrap;
        padding: 8px 0;
      }
      .ace + .ace {
        border-top: 1px solid var(--ac-divider);
      }
      .refill {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 6px;
        font-size: 12px;
        background: none;
        border: 1px solid var(--ac-divider);
        border-radius: 10px;
        padding: 8px;
        cursor: pointer;
      }
      .toggle {
        width: 34px;
        height: 18px;
        border-radius: 9px;
        background: var(--ac-divider);
        position: relative;
      }
      .toggle span {
        position: absolute;
        top: 2px;
        left: 2px;
        width: 14px;
        height: 14px;
        border-radius: 50%;
        background: #fff;
        transition: left 150ms ease;
      }
      .refill.on .toggle {
        background: var(--ac-accent);
      }
      .refill.on .toggle span {
        left: 18px;
      }
      .spools {
        flex: 1 1 210px;
        display: flex;
        justify-content: space-around;
        gap: 4px;
      }
      .spool {
        flex: none;
      }
      .ace .dry {
        margin-left: auto;
      }
      @container (max-width: 420px) {
        .spools {
          order: 3;
          flex-basis: 100%;
        }
      }
      .spool {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;
        background: none;
        border: none;
        cursor: pointer;
        padding: 2px;
      }
      .ring {
        width: 44px;
        height: 44px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.2);
      }
      .spool.feeding .ring {
        outline: 3px solid var(--ac-accent);
        outline-offset: 2px;
      }
      .ring span {
        width: 20px;
        height: 20px;
        border-radius: 50%;
        background: rgba(255, 255, 255, 0.9);
        color: #111;
        font-size: 11px;
        font-weight: 600;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .material {
        font-size: 12px;
      }
      .insights {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
        gap: 8px;
      }
      .tile {
        display: flex;
        flex-direction: column;
        gap: 2px;
        padding: 8px 10px;
        border-radius: 8px;
        background: var(--ac-surface-2);
        font-size: 13px;
      }
      .tile strong {
        font-size: 16px;
      }
    `],fe("anycubic-card",_i);const bi=["Status","ETA","Elapsed","Remaining"],vi=["Online","Availability","Project","Layer"],yi=["Hotend","Bed","T Hotend","T Bed"];function $i(e){return void 0!==e.id("multi_color_box_fw_version","update")?[...bi,...yi,...vi,...St]:e.isFilament?[...bi,...yi,...vi]:[...bi,...vi]}const wi=[{key:"full",config:{mediaView:"printer",showControls:!0,showMoveButtons:!0,sections:["filament"],alwaysShow:!0}},{key:"model",config:{mediaView:"printer_model",showControls:!0,showMoveButtons:!1,alwaysShow:!0}},{key:"compact",config:{mediaView:"printer",showControls:!1,showMoveButtons:!1,alwaysShow:!0,monitoredStats:["Status","ETA"]}},{key:"vertical",config:{vertical:!0,mediaView:"printer",showControls:!0,showMoveButtons:!1,alwaysShow:!0}}];class xi extends ce{constructor(){super(...arguments),this.panelConfig={}}t(e){return Re(this.hass?.language,e)}f(e){return this.t(`panels.main.cards.main.fields.${e}`)}heroConfig(e){const t=Nt(this.panelConfig,Dt);return{...this.panelConfig,printer_id:this.deviceId,monitoredStats:t.monitoredStats??$i(e)}}firmwareState(e,t){const i=e.value(t,"update");return"on"===i?this.t("common.values.update_available"):"off"===i?this.t("common.values.up_to_date"):void 0}onOff(e,t,i,r){const n=e.isOn(t);return void 0===n?void 0:this.t(n?i:r)}tile(e,t){const i=t.filter(e=>void 0!==e[1]&&null!==e[1]&&""!==e[1]);return i.length?R`<ha-card class="tile">
      <h3>${e}</h3>
      <dl>
        ${i.map(([e,t])=>R`<div><dt>${e}</dt><dd>${t}</dd></div>`)}
      </dl>
    </ha-card>`:K}renderRail(e){const t=e.device,i=fi(e.num("dry_status_remaining_time"),e.num("dry_status_total_duration"),Me(this.hass)),r=t?.connections?.[0]?.[1],n=[[this.f("printer_name"),e.name],[this.f("printer_id"),t?.serial_number],[this.f("printer_mac"),r]].filter(e=>e[1]);return R`<div class="rail">
      ${this.tile(this.t("panels.main.groups.machine"),[[this.f("printer_model"),t?.model],[this.f("printer_fw_version"),t?.sw_version],[this.f("printer_fw_update_available"),this.firmwareState(e,"fw_version")],[this.f("printer_online"),this.onOff(e,"printer_online","common.values.online","common.values.offline")],[this.f("printer_available"),this.onOff(e,"is_available","common.values.available","common.values.busy")]])}
      ${this.tile(this.t("panels.main.groups.ace"),[[this.f("ace_fw_update_available"),this.firmwareState(e,"multi_color_box_fw_version")],[this.f("drying_active"),this.onOff(e,"dry_status_is_drying","common.values.drying","common.values.not_drying")],[this.f("drying_progress"),i]])}
      ${n.length?R`<ha-card class="tile">
            <details>
              <summary>${this.t("panels.main.groups.diagnostics")}</summary>
              <dl>
                ${n.map(([e,t])=>R`<div><dt>${e}</dt><dd>${t}</dd></div>`)}
              </dl>
            </details>
          </ha-card>`:K}
    </div>`}async copy(e,t){await async function(e){try{if(navigator.clipboard&&window.isSecureContext)return await navigator.clipboard.writeText(e),!0}catch{}const t=document.createElement("textarea");t.value=e,t.setAttribute("readonly",""),t.style.position="fixed",t.style.opacity="0",document.body.appendChild(t),t.select();let i=!1;try{i=document.execCommand("copy")}catch{i=!1}return t.remove(),i}(t)&&(this.copied=e,window.setTimeout(()=>{this.copied===e&&(this.copied=void 0)},1500))}renderGallery(){return R`<section class="gallery">
      <h2>${this.t("panels.main.presets.title")}</h2>
      <p class="muted">${this.t("panels.main.presets.lede")}</p>
      <div class="grid">
        ${wi.map(({key:e,config:t})=>{const i={printer_id:this.deviceId??"<device id>",...t},r=function(e){const t=["type: custom:anycubic-card"];for(const[i,r]of Object.entries(e))if("type"!==i&&null!=r)if(Array.isArray(r))if(0===r.length)t.push(`${i}: []`);else{t.push(`${i}:`);for(const e of r)t.push(`  - ${Ot(e)}`)}else t.push(`${i}: ${Ot(r)}`);return t.join("\n")}(i),n=this.copied===e;return R`<ha-card class="preset">
            <header>
              <strong>${this.t(`panels.main.presets.${e}`)}</strong>
              <button class="btn" @click=${()=>this.copy(e,r)}>
                ${Ke(n?"M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z":"M19,21H8V7H19M19,5H8A2,2 0 0,0 6,7V21A2,2 0 0,0 8,23H19A2,2 0 0,0 21,21V7A2,2 0 0,0 19,5M16,1H4A2,2 0 0,0 2,3V17H4V3H16V1Z",18)}
                ${this.t(n?"panels.main.presets.copied":"panels.main.presets.copy")}
              </button>
            </header>
            <div class="preview" inert>
              <anycubic-card .hass=${this.hass} .preview=${!0} .cardConfig=${i}></anycubic-card>
            </div>
            <pre>${r}</pre>
          </ha-card>`})}
      </div>
    </section>`}render(){const e=new ze(this.hass,this.deviceId);return R`<div class="top">
        <div class="hero">
          <anycubic-card .hass=${this.hass} .defaults=${Dt} .cardConfig=${this.heroConfig(e)}></anycubic-card>
        </div>
        ${this.renderRail(e)}
      </div>
      ${this.renderGallery()}`}}xi.properties={hass:{attribute:!1},deviceId:{type:String},panelConfig:{attribute:!1},copied:{state:!0}},xi.styles=[Ge,s`
      :host {
        display: block;
      }
      .top {
        display: grid;
        gap: 16px;
      }
      @media (min-width: 1100px) {
        .top {
          grid-template-columns: minmax(0, 2fr) minmax(320px, 1fr);
          align-items: start;
        }
      }
      .rail {
        display: flex;
        flex-direction: column;
        gap: 16px;
      }
      .tile {
        padding: 12px 16px;
      }
      h3 {
        margin: 0 0 8px;
        font-size: 16px;
        font-weight: 500;
      }
      dl {
        margin: 0;
      }
      dl div {
        display: flex;
        justify-content: space-between;
        gap: 12px;
        padding: 4px 0;
        border-bottom: 1px solid color-mix(in srgb, var(--ac-divider) 60%, transparent);
      }
      dl div:last-child {
        border-bottom: none;
      }
      dt {
        color: var(--ac-muted);
      }
      dd {
        margin: 0;
        text-align: right;
        overflow-wrap: anywhere;
      }
      summary {
        cursor: pointer;
        font-weight: 500;
      }
      details[open] summary {
        margin-bottom: 8px;
      }
      .gallery {
        margin-top: 32px;
      }
      .gallery h2 {
        margin: 0 0 4px;
        font-size: 20px;
        font-weight: 500;
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 380px));
        gap: 16px;
        margin-top: 12px;
      }
      .preset {
        padding: 12px;
        display: flex;
        flex-direction: column;
        gap: 12px;
        min-width: 0;
      }
      .preset header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
      }
      .preview {
        pointer-events: none;
        user-select: none;
      }
      pre {
        margin: 0;
        padding: 10px;
        border-radius: 8px;
        background: var(--ac-surface-2);
        font-size: 12px;
        overflow-x: auto;
        max-width: 100%;
      }
    `],fe("anycubic-main-page",xi);class ki extends ce{constructor(){super(...arguments),this.mode="no_cloud_save",this.slots="",this.status="idle"}t(e){return Re(this.hass?.language,e)}edited(){this.error=void 0,"working"!==this.status&&(this.status="idle")}async upload(e){const t=this.hass;if(!t.fetchWithAuth)throw new Error("File upload is not available");const i=new FormData;i.append("file",e);const r=await t.fetchWithAuth("/api/file_upload",{method:"POST",body:i});if(!r.ok)throw new Error(`${r.status} ${r.statusText}`);const n=await r.json();if(!n.file_id)throw new Error("Upload returned no file id");return n.file_id}async print(e,t){if(ye("light"),!this.file)return void(this.error=this.t("panels.print.no_file"));const i=function(e){const t=e.split(/[\s,;，；、]+/).filter(e=>""!==e),i=t.map(Number);if(!i.some(e=>!Number.isInteger(e)||e<1))return i}(this.slots);if(!t||void 0!==i&&0!==i.length){this.status="working",this.error=void 0;try{const r={uploaded_gcode_file:await this.upload(this.file)};t&&i&&(r.slot_number=i),await Je(this.hass,e,`print_and_upload_${this.mode}`,r),this.status="done",ye("success")}catch(e){this.status="failed",this.error=e instanceof Error?e.message:String(e?.message??e),ye("failure")}}else this.error=this.t("panels.print.slots_invalid")}render(){const e=new ze(this.hass,this.deviceId),t=e.aceActive(0),i="working"===this.status;return R`<ha-card>
      <label class="field">
        <span>${this.t("panels.print.file")}</span>
        <input
          type="file"
          accept=${".gcode,.pwsp,.pwsq,.zip"}
          ?disabled=${i}
          @change=${e=>{this.file=e.target.files?.[0],this.edited()}}
        />
      </label>
      ${t?R`<label class="field">
            <span>${this.t("panels.print.slots")}</span>
            <input
              .value=${this.slots}
              inputmode="numeric"
              placeholder="1, 2"
              ?disabled=${i}
              @input=${e=>{this.slots=e.target.value,this.edited()}}
            />
          </label>`:K}
      ${this.error?R`<div class="alert" role="alert">${this.error}</div>`:K}
      ${"done"===this.status?R`<p class="ok" role="status">${this.t("panels.print.started")}</p>`:K}
      <div class="actions">
        <button class="btn primary" ?disabled=${i||!e.exists} @click=${()=>this.print(e,t)}>
          ${i?R`<span class="spinner" aria-hidden="true"></span>`:Ke(ge,18)}
          ${i?this.t("panels.print.uploading"):this.t("common.actions.print")}
        </button>
      </div>
    </ha-card>`}}ki.properties={hass:{attribute:!1},deviceId:{type:String},mode:{type:String},file:{state:!0},slots:{state:!0},status:{state:!0},error:{state:!0}},ki.styles=[Ge,s`
      ha-card {
        display: block;
        padding: 16px;
      }
      .field {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin-bottom: 16px;
      }
      .field span {
        font-weight: 500;
      }
      .actions {
        display: flex;
        justify-content: flex-end;
      }
      .alert {
        border-left: 4px solid var(--ac-problem);
        background: color-mix(in srgb, var(--ac-problem) 10%, transparent);
        padding: 8px 12px;
        border-radius: 4px;
        margin-bottom: 12px;
      }
      .ok {
        color: var(--ac-printing);
      }
      .spinner {
        width: 16px;
        height: 16px;
        border-radius: 50%;
        border: 2px solid currentColor;
        border-right-color: transparent;
        animation: spin 800ms linear infinite;
      }
      @keyframes spin {
        to {
          transform: rotate(360deg);
        }
      }
    `],fe("anycubic-print-page",ki);const Ai=["main","local-files","udisk-files","cloud-files","print-no_cloud_save","print-save_in_cloud","debug"],Ci={main:"panels.main.title","local-files":"panels.files_local.title","udisk-files":"panels.files_udisk.title","cloud-files":"panels.files_cloud.title","print-no_cloud_save":"panels.print_no_cloud_save.title","print-save_in_cloud":"panels.print_save_in_cloud.title",debug:"panels.debug.title"};function Si(e){const t=(e??"").split("/").filter(e=>""!==e);return t.length?{deviceId:decodeURIComponent(t[0]),page:t[1]??"main"}:{}}class zi extends ce{constructor(){super(...arguments),this.narrow=!1}t(e){return Re(this.hass?.language,e)}get base(){return this.route?.prefix||"/anycubic_cloud"}pages(){return Ai.filter(e=>"debug"!==e||false)}updated(e){if(!e.has("route")&&!e.has("hass"))return;const{deviceId:t}=Si(this.route?.path);if(t||!this.hass)return;const i=we(this.hass);1===i.length&&ve(`${this.base}/${i[0].id}/main`,!0)}goto(e,t){const i=`${this.base}/${encodeURIComponent(e)}/${t}`;i!==window.location.pathname?ve(i):this.renderRoot.querySelector(".content")?.scrollTo({top:0,behavior:"smooth"})}renderSelect(){const e=we(this.hass);return R`<div class="select">
      <p>${this.t(e.length?"panels.initial.printer_select":"panels.initial.no_printers")}</p>
      <div class="printers">
        ${e.map(e=>R`<button class="printer" @click=${()=>this.goto(e.id,"main")}>
            ${Ke(_e,48)}<span>${xe(e)??e.id}</span>
          </button>`)}
      </div>
    </div>`}renderPage(e,t){switch(t){case"main":return R`<anycubic-main-page
          .hass=${this.hass}
          .deviceId=${e}
          .panelConfig=${function(e){const t=e?.config;if(!t||"object"!=typeof t)return{};const i=t.card_config;if(i&&"object"==typeof i&&!Array.isArray(i))return{...i};const r={...t};return delete r._panel_custom,r}(this.panel)}
        ></anycubic-main-page>`;case"local-files":case"udisk-files":case"cloud-files":return R`<anycubic-files-page .hass=${this.hass} .deviceId=${e} .source=${t.split("-")[0]}></anycubic-files-page>`;case"print-no_cloud_save":case"print-save_in_cloud":return R`<anycubic-print-page .hass=${this.hass} .deviceId=${e} .mode=${t.slice(6)}></anycubic-print-page>`;default:return R`<p class="note">${this.t("common.messages.page_not_found")}</p>`}}render(){const{deviceId:e,page:t}=Si(this.route?.path),i=e&&void 0!==this.hass?.devices[e],r="main"===t;return R`<div class="toolbar">
        ${this.narrow?customElements.get("ha-menu-button")?R`<ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button>`:R`<button class="icon-btn menu" @click=${()=>be(this,"hass-toggle-menu")}>${Ke("M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z")}</button>`:K}
        <div class="title">${this.t("title")}</div>
        <div class="version">${We}</div>
      </div>
      ${i?R`<nav class="tabs" role="tablist">
            ${this.pages().map(i=>R`<button role="tab" aria-selected=${i===t?"true":"false"} @click=${()=>this.goto(e,i)}>
                ${this.t(Ci[i])}
              </button>`)}
          </nav>`:K}
      <div class="content">
        <div class="lane ${r?"wide":""}">${i?this.renderPage(e,t):this.renderSelect()}</div>
      </div>`}}zi.properties={hass:{attribute:!1},narrow:{type:Boolean},route:{attribute:!1},panel:{attribute:!1}},zi.styles=[Ge,s`
      :host {
        display: flex;
        flex-direction: column;
        height: 100%;
        background: var(--primary-background-color);
        color: var(--primary-text-color);
      }
      .toolbar {
        display: flex;
        align-items: center;
        gap: 12px;
        height: var(--header-height, 56px);
        padding: 0 16px;
        box-sizing: border-box;
        background: var(--app-header-background-color, var(--primary-color));
        color: var(--app-header-text-color, var(--text-primary-color, #fff));
        border-bottom: var(--app-header-border-bottom, none);
        flex: none;
      }
      .toolbar .menu {
        color: inherit;
      }
      .title {
        flex: 1;
        font-size: 20px;
        font-weight: 400;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .version {
        font-size: 12px;
        opacity: 0.8;
      }
      .tabs {
        display: flex;
        overflow-x: auto;
        scrollbar-width: none;
        background: var(--app-header-background-color, var(--primary-color));
        flex: none;
      }
      .tabs button {
        flex: none;
        background: none;
        border: none;
        border-bottom: 2px solid transparent;
        color: var(--app-header-text-color, var(--text-primary-color, #fff));
        opacity: 0.75;
        padding: 12px 16px;
        text-transform: uppercase;
        font-size: 14px;
        font-weight: 500;
        cursor: pointer;
      }
      .tabs button[aria-selected="true"] {
        opacity: 1;
        border-bottom-color: currentColor;
      }
      .content {
        flex: 1;
        overflow-y: auto;
        padding: 16px;
      }
      .lane {
        margin: 0 auto;
        max-width: 1024px;
      }
      .lane.wide {
        max-width: 1600px;
      }
      @media (max-width: 600px) {
        .content {
          padding: 8px;
        }
      }
      .select {
        text-align: center;
        padding-top: 32px;
      }
      .printers {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 16px;
        margin-top: 16px;
      }
      .printer {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 8px;
        width: 180px;
        padding: 24px 12px;
        border-radius: var(--ac-radius);
        border: 1px solid var(--ac-divider);
        background: var(--ac-surface);
        cursor: pointer;
        font-size: 16px;
      }
      .printer:hover {
        border-color: var(--ac-accent);
      }
      .debug {
        white-space: pre-wrap;
        font-size: 12px;
      }
    `],fe("anycubic-cloud-panel",zi),console.info(`%c anycubic-cloud-panel %c ${We} `,"background:#1976d2;color:#fff;border-radius:3px 0 0 3px","background:#555;color:#fff;border-radius:0 3px 3px 0");
