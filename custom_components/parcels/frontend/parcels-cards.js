var bt=globalThis,vt=bt.ShadowRoot&&(bt.ShadyCSS===void 0||bt.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,mr=Symbol(),mn=new WeakMap,tt=class{constructor(e,r,n){if(this._$cssResult$=!0,n!==mr)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=r}get styleSheet(){let e=this.o,r=this.t;if(vt&&e===void 0){let n=r!==void 0&&r.length===1;n&&(e=mn.get(r)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),n&&mn.set(r,e))}return e}toString(){return this.cssText}},hn=t=>new tt(typeof t=="string"?t:t+"",void 0,mr),R=(t,...e)=>{let r=t.length===1?t[0]:e.reduce((n,s,o)=>n+(a=>{if(a._$cssResult$===!0)return a.cssText;if(typeof a=="number")return a;throw Error("Value passed to 'css' function must be a 'css' function result: "+a+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(s)+t[o+1],t[0]);return new tt(r,t,mr)},fn=(t,e)=>{if(vt)t.adoptedStyleSheets=e.map(r=>r instanceof CSSStyleSheet?r:r.styleSheet);else for(let r of e){let n=document.createElement("style"),s=bt.litNonce;s!==void 0&&n.setAttribute("nonce",s),n.textContent=r.cssText,t.appendChild(n)}},hr=vt?t=>t:t=>t instanceof CSSStyleSheet?(e=>{let r="";for(let n of e.cssRules)r+=n.cssText;return hn(r)})(t):t;var{is:go,defineProperty:_o,getOwnPropertyDescriptor:bo,getOwnPropertyNames:vo,getOwnPropertySymbols:yo,getPrototypeOf:wo}=Object,yt=globalThis,gn=yt.trustedTypes,ko=gn?gn.emptyScript:"",$o=yt.reactiveElementPolyfillSupport,rt=(t,e)=>t,fr={toAttribute(t,e){switch(e){case Boolean:t=t?ko:null;break;case Object:case Array:t=t==null?t:JSON.stringify(t)}return t},fromAttribute(t,e){let r=t;switch(e){case Boolean:r=t!==null;break;case Number:r=t===null?null:Number(t);break;case Object:case Array:try{r=JSON.parse(t)}catch{r=null}}return r}},bn=(t,e)=>!go(t,e),_n={attribute:!0,type:String,converter:fr,reflect:!1,useDefault:!1,hasChanged:bn};Symbol.metadata??=Symbol("metadata"),yt.litPropertyMetadata??=new WeakMap;var ue=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,r=_n){if(r.state&&(r.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((r=Object.create(r)).wrapped=!0),this.elementProperties.set(e,r),!r.noAccessor){let n=Symbol(),s=this.getPropertyDescriptor(e,n,r);s!==void 0&&_o(this.prototype,e,s)}}static getPropertyDescriptor(e,r,n){let{get:s,set:o}=bo(this.prototype,e)??{get(){return this[r]},set(a){this[r]=a}};return{get:s,set(a){let d=s?.call(this);o?.call(this,a),this.requestUpdate(e,d,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??_n}static _$Ei(){if(this.hasOwnProperty(rt("elementProperties")))return;let e=wo(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(rt("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(rt("properties"))){let r=this.properties,n=[...vo(r),...yo(r)];for(let s of n)this.createProperty(s,r[s])}let e=this[Symbol.metadata];if(e!==null){let r=litPropertyMetadata.get(e);if(r!==void 0)for(let[n,s]of r)this.elementProperties.set(n,s)}this._$Eh=new Map;for(let[r,n]of this.elementProperties){let s=this._$Eu(r,n);s!==void 0&&this._$Eh.set(s,r)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let r=[];if(Array.isArray(e)){let n=new Set(e.flat(1/0).reverse());for(let s of n)r.unshift(hr(s))}else e!==void 0&&r.push(hr(e));return r}static _$Eu(e,r){let n=r.attribute;return n===!1?void 0:typeof n=="string"?n:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,r=this.constructor.elementProperties;for(let n of r.keys())this.hasOwnProperty(n)&&(e.set(n,this[n]),delete this[n]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return fn(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,r,n){this._$AK(e,n)}_$ET(e,r){let n=this.constructor.elementProperties.get(e),s=this.constructor._$Eu(e,n);if(s!==void 0&&n.reflect===!0){let o=(n.converter?.toAttribute!==void 0?n.converter:fr).toAttribute(r,n.type);this._$Em=e,o==null?this.removeAttribute(s):this.setAttribute(s,o),this._$Em=null}}_$AK(e,r){let n=this.constructor,s=n._$Eh.get(e);if(s!==void 0&&this._$Em!==s){let o=n.getPropertyOptions(s),a=typeof o.converter=="function"?{fromAttribute:o.converter}:o.converter?.fromAttribute!==void 0?o.converter:fr;this._$Em=s;let d=a.fromAttribute(r,o.type);this[s]=d??this._$Ej?.get(s)??d,this._$Em=null}}requestUpdate(e,r,n,s=!1,o){if(e!==void 0){let a=this.constructor;if(s===!1&&(o=this[e]),n??=a.getPropertyOptions(e),!((n.hasChanged??bn)(o,r)||n.useDefault&&n.reflect&&o===this._$Ej?.get(e)&&!this.hasAttribute(a._$Eu(e,n))))return;this.C(e,r,n)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,r,{useDefault:n,reflect:s,wrapped:o},a){n&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,a??r??this[e]),o!==!0||a!==void 0)||(this._$AL.has(e)||(this.hasUpdated||n||(r=void 0),this._$AL.set(e,r)),s===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(r){Promise.reject(r)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[s,o]of this._$Ep)this[s]=o;this._$Ep=void 0}let n=this.constructor.elementProperties;if(n.size>0)for(let[s,o]of n){let{wrapped:a}=o,d=this[s];a!==!0||this._$AL.has(s)||d===void 0||this.C(s,void 0,o,d)}}let e=!1,r=this._$AL;try{e=this.shouldUpdate(r),e?(this.willUpdate(r),this._$EO?.forEach(n=>n.hostUpdate?.()),this.update(r)):this._$EM()}catch(n){throw e=!1,this._$EM(),n}e&&this._$AE(r)}willUpdate(e){}_$AE(e){this._$EO?.forEach(r=>r.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(r=>this._$ET(r,this[r])),this._$EM()}updated(e){}firstUpdated(e){}};ue.elementStyles=[],ue.shadowRootOptions={mode:"open"},ue[rt("elementProperties")]=new Map,ue[rt("finalized")]=new Map,$o?.({ReactiveElement:ue}),(yt.reactiveElementVersions??=[]).push("2.1.2");var _r=globalThis,vn=t=>t,wt=_r.trustedTypes,yn=wt?wt.createPolicy("lit-html",{createHTML:t=>t}):void 0,br="$lit$",pe=`lit$${Math.random().toFixed(9).slice(2)}$`,vr="?"+pe,xo=`<${vr}>`,Oe=document,it=()=>Oe.createComment(""),st=t=>t===null||typeof t!="object"&&typeof t!="function",yr=Array.isArray,Rn=t=>yr(t)||typeof t?.[Symbol.iterator]=="function",gr=`[ 	
\f\r]`,nt=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,wn=/-->/g,kn=/>/g,Le=RegExp(`>|${gr}(?:([^\\s"'>=/]+)(${gr}*=${gr}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),$n=/'/g,xn=/"/g,Tn=/^(?:script|style|textarea|title)$/i,wr=t=>(e,...r)=>({_$litType$:t,strings:e,values:r}),l=wr(1),Kl=wr(2),Gl=wr(3),P=Symbol.for("lit-noChange"),c=Symbol.for("lit-nothing"),Sn=new WeakMap,Ie=Oe.createTreeWalker(Oe,129);function En(t,e){if(!yr(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return yn!==void 0?yn.createHTML(e):e}var An=(t,e)=>{let r=t.length-1,n=[],s,o=e===2?"<svg>":e===3?"<math>":"",a=nt;for(let d=0;d<r;d++){let u=t[d],h,g,m=-1,f=0;for(;f<u.length&&(a.lastIndex=f,g=a.exec(u),g!==null);)f=a.lastIndex,a===nt?g[1]==="!--"?a=wn:g[1]!==void 0?a=kn:g[2]!==void 0?(Tn.test(g[2])&&(s=RegExp("</"+g[2],"g")),a=Le):g[3]!==void 0&&(a=Le):a===Le?g[0]===">"?(a=s??nt,m=-1):g[1]===void 0?m=-2:(m=a.lastIndex-g[2].length,h=g[1],a=g[3]===void 0?Le:g[3]==='"'?xn:$n):a===xn||a===$n?a=Le:a===wn||a===kn?a=nt:(a=Le,s=void 0);let _=a===Le&&t[d+1].startsWith("/>")?" ":"";o+=a===nt?u+xo:m>=0?(n.push(h),u.slice(0,m)+br+u.slice(m)+pe+_):u+pe+(m===-2?d:_)}return[En(t,o+(t[r]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),n]},ot=class t{constructor({strings:e,_$litType$:r},n){let s;this.parts=[];let o=0,a=0,d=e.length-1,u=this.parts,[h,g]=An(e,r);if(this.el=t.createElement(h,n),Ie.currentNode=this.el.content,r===2||r===3){let m=this.el.content.firstChild;m.replaceWith(...m.childNodes)}for(;(s=Ie.nextNode())!==null&&u.length<d;){if(s.nodeType===1){if(s.hasAttributes())for(let m of s.getAttributeNames())if(m.endsWith(br)){let f=g[a++],_=s.getAttribute(m).split(pe),b=/([.?@])?(.*)/.exec(f);u.push({type:1,index:o,name:b[2],strings:_,ctor:b[1]==="."?$t:b[1]==="?"?xt:b[1]==="@"?St:Me}),s.removeAttribute(m)}else m.startsWith(pe)&&(u.push({type:6,index:o}),s.removeAttribute(m));if(Tn.test(s.tagName)){let m=s.textContent.split(pe),f=m.length-1;if(f>0){s.textContent=wt?wt.emptyScript:"";for(let _=0;_<f;_++)s.append(m[_],it()),Ie.nextNode(),u.push({type:2,index:++o});s.append(m[f],it())}}}else if(s.nodeType===8)if(s.data===vr)u.push({type:2,index:o});else{let m=-1;for(;(m=s.data.indexOf(pe,m+1))!==-1;)u.push({type:7,index:o}),m+=pe.length-1}o++}}static createElement(e,r){let n=Oe.createElement("template");return n.innerHTML=e,n}};function Ne(t,e,r=t,n){if(e===P)return e;let s=n!==void 0?r._$Co?.[n]:r._$Cl,o=st(e)?void 0:e._$litDirective$;return s?.constructor!==o&&(s?._$AO?.(!1),o===void 0?s=void 0:(s=new o(t),s._$AT(t,r,n)),n!==void 0?(r._$Co??=[])[n]=s:r._$Cl=s),s!==void 0&&(e=Ne(t,s._$AS(t,e.values),s,n)),e}var kt=class{constructor(e,r){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=r}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:r},parts:n}=this._$AD,s=(e?.creationScope??Oe).importNode(r,!0);Ie.currentNode=s;let o=Ie.nextNode(),a=0,d=0,u=n[0];for(;u!==void 0;){if(a===u.index){let h;u.type===2?h=new Be(o,o.nextSibling,this,e):u.type===1?h=new u.ctor(o,u.name,u.strings,this,e):u.type===6&&(h=new Rt(o,this,e)),this._$AV.push(h),u=n[++d]}a!==u?.index&&(o=Ie.nextNode(),a++)}return Ie.currentNode=Oe,s}p(e){let r=0;for(let n of this._$AV)n!==void 0&&(n.strings!==void 0?(n._$AI(e,n,r),r+=n.strings.length-2):n._$AI(e[r])),r++}},Be=class t{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,r,n,s){this.type=2,this._$AH=c,this._$AN=void 0,this._$AA=e,this._$AB=r,this._$AM=n,this.options=s,this._$Cv=s?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,r=this._$AM;return r!==void 0&&e?.nodeType===11&&(e=r.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,r=this){e=Ne(this,e,r),st(e)?e===c||e==null||e===""?(this._$AH!==c&&this._$AR(),this._$AH=c):e!==this._$AH&&e!==P&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):Rn(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==c&&st(this._$AH)?this._$AA.nextSibling.data=e:this.T(Oe.createTextNode(e)),this._$AH=e}$(e){let{values:r,_$litType$:n}=e,s=typeof n=="number"?this._$AC(e):(n.el===void 0&&(n.el=ot.createElement(En(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===s)this._$AH.p(r);else{let o=new kt(s,this),a=o.u(this.options);o.p(r),this.T(a),this._$AH=o}}_$AC(e){let r=Sn.get(e.strings);return r===void 0&&Sn.set(e.strings,r=new ot(e)),r}k(e){yr(this._$AH)||(this._$AH=[],this._$AR());let r=this._$AH,n,s=0;for(let o of e)s===r.length?r.push(n=new t(this.O(it()),this.O(it()),this,this.options)):n=r[s],n._$AI(o),s++;s<r.length&&(this._$AR(n&&n._$AB.nextSibling,s),r.length=s)}_$AR(e=this._$AA.nextSibling,r){for(this._$AP?.(!1,!0,r);e!==this._$AB;){let n=vn(e).nextSibling;vn(e).remove(),e=n}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},Me=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,r,n,s,o){this.type=1,this._$AH=c,this._$AN=void 0,this.element=e,this.name=r,this._$AM=s,this.options=o,n.length>2||n[0]!==""||n[1]!==""?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=c}_$AI(e,r=this,n,s){let o=this.strings,a=!1;if(o===void 0)e=Ne(this,e,r,0),a=!st(e)||e!==this._$AH&&e!==P,a&&(this._$AH=e);else{let d=e,u,h;for(e=o[0],u=0;u<o.length-1;u++)h=Ne(this,d[n+u],r,u),h===P&&(h=this._$AH[u]),a||=!st(h)||h!==this._$AH[u],h===c?e=c:e!==c&&(e+=(h??"")+o[u+1]),this._$AH[u]=h}a&&!s&&this.j(e)}j(e){e===c?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},$t=class extends Me{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===c?void 0:e}},xt=class extends Me{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==c)}},St=class extends Me{constructor(e,r,n,s,o){super(e,r,n,s,o),this.type=5}_$AI(e,r=this){if((e=Ne(this,e,r,0)??c)===P)return;let n=this._$AH,s=e===c&&n!==c||e.capture!==n.capture||e.once!==n.once||e.passive!==n.passive,o=e!==c&&(n===c||s);s&&this.element.removeEventListener(this.name,this,n),o&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},Rt=class{constructor(e,r,n){this.element=e,this.type=6,this._$AN=void 0,this._$AM=r,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(e){Ne(this,e)}},Cn={M:br,P:pe,A:vr,C:1,L:An,R:kt,D:Rn,V:Ne,I:Be,H:Me,N:xt,U:St,B:$t,F:Rt},So=_r.litHtmlPolyfillSupport;So?.(ot,Be),(_r.litHtmlVersions??=[]).push("3.3.3");var Pn=(t,e,r)=>{let n=r?.renderBefore??e,s=n._$litPart$;if(s===void 0){let o=r?.renderBefore??null;n._$litPart$=s=new Be(e.insertBefore(it(),o),o,void 0,r??{})}return s._$AI(t),s};var kr=globalThis,se=class extends ue{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let r=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Pn(r,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return P}};se._$litElement$=!0,se.finalized=!0,kr.litElementHydrateSupport?.({LitElement:se});var Ro=kr.litElementPolyfillSupport;Ro?.({LitElement:se});(kr.litElementVersions??=[]).push("4.2.2");var q={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},ge=t=>(...e)=>({_$litDirective$:t,values:e}),oe=class{constructor(e){}get _$AU(){return this._$AM._$AU}_$AT(e,r,n){this._$Ct=e,this._$AM=r,this._$Ci=n}_$AS(e,r){return this.update(e,r)}update(e,r){return this.render(...r)}};var{I:To}=Cn,Ln=t=>t;var On=t=>t.strings===void 0,In=()=>document.createComment(""),We=(t,e,r)=>{let n=t._$AA.parentNode,s=e===void 0?t._$AB:e._$AA;if(r===void 0){let o=n.insertBefore(In(),s),a=n.insertBefore(In(),s);r=new To(o,a,t,t.options)}else{let o=r._$AB.nextSibling,a=r._$AM,d=a!==t;if(d){let u;r._$AQ?.(t),r._$AM=t,r._$AP!==void 0&&(u=t._$AU)!==a._$AU&&r._$AP(u)}if(o!==s||d){let u=r._$AA;for(;u!==o;){let h=Ln(u).nextSibling;Ln(n).insertBefore(u,s),u=h}}}return r},_e=(t,e,r=t)=>(t._$AI(e,r),t),Eo={},Tt=(t,e=Eo)=>t._$AH=e,Nn=t=>t._$AH,Et=t=>{t._$AR(),t._$AA.remove()};var Mn=(t,e,r)=>{let n=new Map;for(let s=e;s<=r;s++)n.set(t[s],s);return n},z=ge(class extends oe{constructor(t){if(super(t),t.type!==q.CHILD)throw Error("repeat() can only be used in text expressions")}dt(t,e,r){let n;r===void 0?r=e:e!==void 0&&(n=e);let s=[],o=[],a=0;for(let d of t)s[a]=n?n(d,a):a,o[a]=r(d,a),a++;return{values:o,keys:s}}render(t,e,r){return this.dt(t,e,r).values}update(t,[e,r,n]){let s=Nn(t),{values:o,keys:a}=this.dt(e,r,n);if(!Array.isArray(s))return this.ut=a,o;let d=this.ut??=[],u=[],h,g,m=0,f=s.length-1,_=0,b=o.length-1;for(;m<=f&&_<=b;)if(s[m]===null)m++;else if(s[f]===null)f--;else if(d[m]===a[_])u[_]=_e(s[m],o[_]),m++,_++;else if(d[f]===a[b])u[b]=_e(s[f],o[b]),f--,b--;else if(d[m]===a[b])u[b]=_e(s[m],o[b]),We(t,u[b+1],s[m]),m++,b--;else if(d[f]===a[_])u[_]=_e(s[f],o[_]),We(t,s[m],s[f]),f--,_++;else if(h===void 0&&(h=Mn(a,_,b),g=Mn(d,m,f)),h.has(d[m]))if(h.has(d[f])){let E=g.get(a[_]),ie=E!==void 0?s[E]:null;if(ie===null){let C=We(t,s[m]);_e(C,o[_]),u[_]=C}else u[_]=_e(ie,o[_]),We(t,s[m],ie),s[E]=null;_++}else Et(s[f]),f--;else Et(s[m]),m++;for(;_<=b;){let E=We(t,u[b+1]);_e(E,o[_]),u[_++]=E}for(;m<=f;){let E=s[m++];E!==null&&Et(E)}return this.ut=a,Tt(t,u),P}});var Dn="important",Ao=" !"+Dn,Y=ge(class extends oe{constructor(t){if(super(t),t.type!==q.ATTRIBUTE||t.name!=="style"||t.strings?.length>2)throw Error("The `styleMap` directive must be used in the `style` attribute and must be the only part in the attribute.")}render(t){return Object.keys(t).reduce((e,r)=>{let n=t[r];return n==null?e:e+`${r=r.includes("-")?r:r.replace(/(?:^(webkit|moz|ms|o)|)(?=[A-Z])/g,"-$&").toLowerCase()}:${n};`},"")}update(t,[e]){let{style:r}=t.element;if(this.ft===void 0)return this.ft=new Set(Object.keys(e)),this.render(e);for(let n of this.ft)e[n]==null&&(this.ft.delete(n),n.includes("-")?r.removeProperty(n):r[n]=null);for(let n in e){let s=e[n];if(s!=null){this.ft.add(n);let o=typeof s=="string"&&s.endsWith(Ao);n.includes("-")||o?r.setProperty(n,o?s.slice(0,-11):s,o?Dn:""):r[n]=s}}return P}});var O=ge(class extends oe{constructor(t){if(super(t),t.type!==q.PROPERTY&&t.type!==q.ATTRIBUTE&&t.type!==q.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!On(t))throw Error("`live` bindings can only contain a single expression")}render(t){return t}update(t,[e]){if(e===P||e===c)return e;let r=t.element,n=t.name;if(t.type===q.PROPERTY){if(e===r[n])return P}else if(t.type===q.BOOLEAN_ATTRIBUTE){if(!!e===r.hasAttribute(n))return P}else if(t.type===q.ATTRIBUTE&&r.getAttribute(n)===e+"")return P;return Tt(t),e}});var $r="parcels";function Q(t,e,r){return t.callService($r,e,r,void 0,!1)}async function Fn(t,e,r){let s=(await t.callService($r,e,r,void 0,!1,!0))?.response;if(typeof s!="object"||s===null)return null;let o=s.parcel_id;return typeof o=="string"&&o!==""?o:null}function B(t,e,r={}){return t.callWS({...r,type:`${$r}/${e}`})}var me={amazon:"Amazon Logistics",asendia:"Asendia",bpost:"bpost",brt:"BRT",cainiao:"Cainiao",chronopost:"Chronopost",colissimo:"Colissimo",correos:"Correos",correos_express:"Correos Express",ctt:"CTT",ctt_expresso:"CTT Expresso",deutsche_post:"Deutsche Post",dhl:"DHL",dpd:"DPD",evri:"Evri",fedex:"FedEx",gls:"GLS",hermes:"Hermes",inpost:"InPost",la_poste:"La Poste",mondial_relay:"Mondial Relay",mrw:"MRW",nacex:"Nacex",paack:"Paack",postnl:"PostNL",poste_italiane:"Poste Italiane",royal_mail:"Royal Mail",sda:"SDA",seur:"SEUR",tnt:"TNT",ups:"UPS",usps:"USPS",vinted_go:"Vinted Go",yunexpress:"YunExpress",other:"Other"};function At(){return Object.entries(me).filter(([t])=>t!=="other").map(([t,e])=>({id:t,name:e})).sort((t,e)=>t.name.localeCompare(e.name,"en",{sensitivity:"base"})).concat([{id:"other",name:me.other??"Other"}])}function Hn(t){return Object.hasOwn(me,t)?me[t]??t:t}var i={weekCardName:"Parcels week",weekCardDescription:"A Monday to Sunday calendar of your parcel deliveries.",listCardName:"Parcels without a date",listCardDescription:"Active parcels that don't have a delivery date yet.",todayCardName:"Parcels today",todayCardDescription:"Today's deliveries and pickups, and the next delivery. Hides while there's nothing.",reviewCardName:"Parcels review",reviewCardDescription:"E-mails and possible duplicates that need a decision. Shown to administrators, and to others while one of their private parcels may be a duplicate.",defaultWeekTitle:"Parcels",defaultListTitle:"No date yet",defaultReviewTitle:"Parcels review",defaultTodayTitle:"Today",todayNothing:"Nothing today",todayNext:"Next",todayNextMore:"+{count} that day",todayHiddenNote:"Hidden on the dashboard while there's nothing today and nothing next.",tomorrow:"Tomorrow",loading:"Loading parcels\u2026",loadError:"Couldn't load parcels: {message}",refreshError:"Couldn't update parcels: {message}",unknownError:"Unknown error",close:"Close",cancel:"Cancel",save:"Save",dismissMessage:"Dismiss message",configInvalid:"Invalid configuration: expected a map of options.",configTitle:'Invalid configuration: "title" must be text.',configShowArchived:'Invalid configuration: "show_archived" must be true or false.',configPerson:'Invalid configuration: "person" must be a person, such as person.alex.',configHideWhenEmpty:'Invalid configuration: "hide_when_empty" must be true or false.',previousWeek:"Previous week",nextWeek:"Next week",today:"Today",goToToday:"Go to the current week",weekNavigation:"Week navigation",weekOf:"Week of {range}",refresh:"Check mailboxes now",refreshFailed:"Couldn't check the mailboxes: {message}",addParcel:"Add parcel",calendarFeed:"Deliveries in your phone's calendar",feedTitle:"Deliveries in your calendar",feedIntro:"Your phone's calendar can show the deliveries you see here: Apple Calendar, Google Calendar and Outlook subscribe to a private link, which Parcels keeps up to date.",feedWhat:"Each delivery shows its shop, carrier, status, time window and pickup point, never its tracking number or PIN. Someone else's private parcels aren't in it.",feedItemsOn:'Item names are included, as "Show item names on the lock screen and in calendars" is on in the Parcels options.',feedItemsOff:"Item names aren't included.",feedPrivacy:"Anyone with the link can see these deliveries without signing in, so keep it to yourself. You can make a new link or stop sharing here at any time.",feedLoading:"Loading your link\u2026",feedCreate:"Make a link",feedLink:"Your calendar link",feedCopy:"Copy link",feedCopied:"Copied. Paste it in your calendar app.",feedCopyFailed:"Couldn't copy automatically. The link is selected, so you can copy it yourself.",feedHowTitle:"Adding it to a calendar",feedHowApple:"iPhone and iPad: in Settings, Apps \u203A Calendar \u203A Calendar Accounts \u203A Add Account \u203A Other \u203A Add Subscribed Calendar, then paste the link. Mac: in Calendar, File \u203A New Calendar Subscription.",feedHowGoogle:"Google Calendar: on a computer, in Google Calendar, Other calendars \u203A + \u203A From URL, then paste the link. Google can take hours to show changes.",feedHowOutlook:"Outlook: Add calendar \u203A Subscribe from web, then paste the link.",feedReach:"Calendar apps fetch the link from Home Assistant, so your phone must reach this address. Google and Outlook fetch it from their servers, so for them it must be reachable from the internet.",feedNoUrl:"Home Assistant doesn't know its own address, so this is the one this browser uses. Set Home Assistant's URLs in Settings \u203A System \u203A Network.",feedReset:"New link",feedResetAsk:"Make a new link? The current one stops working: calendars that use it stop updating until you give them the new one.",feedResetDone:"New link made. The old one no longer works.",feedDelete:"Stop sharing",feedDeleteAsk:"Stop sharing? The link stops working, and calendars that use it stop updating. Remove the calendar from them too.",feedDeleteDone:"Sharing stopped. The link no longer works.",noDeliveriesThisWeek:"No deliveries this week",noDeliveriesThisDay:"No deliveries",filterLabel:"Show parcels",filterAll:"All",filterActive:"Active",filterRecent:"Recent",filterRecentHint:"Changed or expected this week",filterCompleted:"Completed",filterAttention:"Needs attention",filterAttentionHint:"Late, past their delivery window, without news for days, or delayed",filterEmptyWeek:"Nothing to show this week with this filter",filterNote:"Filter: {filter}",filterShowAll:"Show all",todayTag:"Today",lateGroup:"Late",lateExpected:"Late \xB7 expected {date}",lateSince:"Late \xB7 since {date}",lateExpectedLabel:"Late, expected {date}",lateSinceLabel:"Late since {date}",attentionOne:"1 needs attention",attentionMany:"{count} need attention",attentionLabel:"Show the parcels that need attention",attentionLaterOne:"1 more in a later week",attentionLater:"{count} more in later weeks",attentionLaterLabel:"Go to the first later week with a parcel that needs attention",windowMissed:"Window missed",windowMissedAt:"Window missed \xB7 {window}",windowMissedLabel:"Delivery window missed",windowMissedAtLabel:"Delivery window {window} missed",stuckOne:"No news for 1 working day",stuckDays:"No news for {count} working days",stuckNoDays:"No news for a while",delayed:"Delayed",noticeWindowMissed:"It was expected today, {window}, and isn't delivered yet.",noticeLate:"It was expected on {date} and isn't delivered yet.",noticeLateSince:"A delivery was missed or there was a problem on {date}, and it isn't delivered yet.",noticeStuck:"{stuck}: the last came {when}. The carrier's tracking may know more.",noticeStuckNoWhen:"{stuck}. The carrier's tracking may know more.",noticeDelayed:"The carrier said it's delayed ({when}).",noticeDelayedNoWhen:"The carrier said it's delayed.",estimated:"Estimated {date}",estimatedOn:"estimated {date}",estimateShopCarrier:"{count} earlier deliveries by {carrier} from this shop",estimateCarrier:"{count} earlier deliveries by {carrier}",estimateShop:"{count} earlier deliveries from this shop",estimateThisCarrier:"this carrier",estimateSameDay:"the same day",estimateOneDay:"1 working day",estimateDays:"{count} working days",estimateDayRange:"{low}\u2013{high} working days",estimateAfterShipping:"after shipping",estimateAfterOrder:"after the order",estimateReason:"From {deliveries}, which mostly took {days} {after}.",attentionReviewOne:"1 to review",attentionReview:"{count} to review",attentionReviewLabel:"Go to Needs review",reviewCardMissing:"Add the Parcels review card to this page to see what needs review.",privateParcel:"Private parcel",unnamedParcel:"Parcel",packages:"{count} packages",carrierNotKnown:"Carrier not known yet",carrierNotKnownLabel:"carrier not known yet",carrierIs:"carrier {carrier}",hasCode:"PIN in the details",pin:"PIN {code}",unknownSeller:"Unknown seller",itemsCount:"{count} items",itemsNotKnown:"Items not known yet",possibly:"Possibly: {items}",possiblyOr:" or ",itemsMore:"{name} +{count}",possibleMatches:"Possibly the same package as",possibleHintOrderMany:"Not confirmed: the carrier's e-mails for these deliveries don't name an order. Merge the one this package came in, or rule out the others.",possibleHintOrderOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge it if this package came in it, or rule it out.",possibleHintDeliveryMany:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order that came in it, or rule out the others.",possibleHintDeliveryOne:"Not confirmed: the carrier's e-mails for this delivery don't name an order. Merge the order if it came in it, or rule it out.",possibleHintStemMany:"Not confirmed: this parcel's e-mails name only a shipment that several packages share. Merge the package they're about, or rule out the others.",possibleHintStemOne:"Not confirmed: this parcel's e-mails name only a shipment reference. Merge the package if they're about it, or rule it out.",possibleHintShipment:"Not confirmed: an e-mail names only the shipment this package is part of. Merge it if it's about this package, or rule it out.",possibleHintAmazonMany:"Not confirmed: Amazon's tracking fits these deliveries equally well. Merge the one this package came in, or rule out the others.",possibleHintAmazonOne:"Not confirmed: Amazon's tracking fits this delivery's times. Merge it if this package came in it, or rule it out.",possibleHintAmazonDeliveryMany:"Not confirmed: Amazon's tracking of these orders fits this delivery's times. Merge the ones that came in it, and rule out the rest.",possibleHintAmazonDeliveryOne:"Not confirmed: Amazon's tracking of this order fits this delivery's times. Merge the order if it came in it, or rule it out.",possibleHintSameOrderMany:"Not confirmed: these name the same order, which may come in more than one package. Merge the one about this package, or rule out the others.",possibleHintSameOrderOne:"Not confirmed: both name the same order, which may come in more than one package. Merge it if it's about the same package, or rule it out.",candidateEmail:"1 e-mail from {name}",candidateEmails:"{count} e-mails from {name}",candidateUpdate:"1 update from {name}",candidateUpdates:"{count} updates from {name}",candidateMore:"+{count} more",carrierEmailsNoItems:"Carrier e-mails don't list items",trackingNoItems:"Tracking updates don't list items",couldAlsoBe:"Could also be: {list}",couldAlsoBeOrder:"{items} (order {tail})",notThisOne:"Not this one",notThisOneLabel:"{candidate} isn't {title}",aiBadge:"AI",aiBadgeLabel:"found by the local AI",aiFilledLabel:"details filled in by the local AI",privateLabel:"private",autoMerged:"Auto-merged \u2014 check",autoMergedLabel:"merged automatically, please check",undo:"Undo",undoMergeLabel:"Undo the automatic merge of {title}",undoFailed:"Couldn't undo the merge: {message}",keep:"Keep",keepMergeLabel:"Keep the automatic merge of {title}",keepFailed:"Couldn't keep the merge: {message}",inferred:"Delivery inferred \u2014 check",inferredLabel:"delivery inferred, please check",undoInferredLabel:"Undo the inferred delivery of {title}",undoInferredFailed:"Couldn't undo the delivery: {message}",keepInferredLabel:"Keep the inferred delivery of {title}",keepInferredFailed:"Couldn't keep the delivery: {message}",handDeliveredNotice:"Marked delivered by hand. Undo if it hasn't arrived.",undoHandDeliveredLabel:"Undo marking {title} delivered",awaitingNumber:"No tracking number from the shop",awaitingNumberLabel:"no tracking number from the shop",awaitingNumberNotice:"No tracking number from the shop. Find it on the shop's order page, then add it here.",awaitingNumberNoLinkNotice:"No tracking number from the shop. Find it in your account on the shop's website, then add it here.",openOrderPage:"Open order page",openOrderPageLabel:"Open the order page of {title}",addTrackingNumber:"Add tracking number",addTrackingNumberLabel:"Add a tracking number to {title}",addTrackingNumberHint:"Parcels finds the carrier from the number.",continuesBefore:"started before this week",continuesAfter:"continues after this week",deliveredOn:"delivered {date}",returnedOn:"returned {date}",expectedOn:"expected {date}",readyForPickupSince:"ready for pickup since {date}",statusOn:"{status} on {date}",windowFrom:"from {time}",windowUntil:"until {time}",noUndatedParcels:"Every active parcel has a delivery date.",noUndatedMatch:"No parcels without a date match this filter.",tabReview:"Needs review",tabFiltered:"Filtered",tabCount:"{label} ({count})",possibleDuplicate:"Possible duplicate",suggestionTitle:"Same parcel as {parcel}?",suggestionHint:"Merge the parcel that is the same one, or keep them apart.",reasonIs:"Reason: {reason}",mergeSuggested:"Merge",mergeSuggestedLabel:"Merge {candidate} into {title}",keepApart:"Keep apart",keepApartLabel:"Keep {title} apart from these parcels",reviewDoneMerged:"Merged. Nothing else to review.",reviewDoneKeptApart:"Kept apart. Nothing else to review.",reviewDoneNothing:"Nothing else to review.",reviewTabs:"Review lists",emptyReview:"Nothing to review.",emptyFiltered:"No filtered e-mails.",filteredHint:"E-mails the local AI classed as not about a parcel, and e-mails removed from a parcel in its details. Restore reads one again.",receivedOn:"Received {date}",noSubject:"(no subject)",mailboxOf:"Mailbox: {owner}",unverifiedSender:"Unverified sender",unverifiedSenderHint:"This e-mail didn't pass the sender checks (DKIM/DMARC). Make sure it's genuine before you accept it.",aiSuggestionLabel:"read by the local AI",suggestion:"Suggestion",noSuggestion:"No suggestion. Use Edit to enter the details yourself.",accept:"Accept",acceptWithChanges:"Accept with changes",edit:"Edit",dismiss:"Dismiss",trustSender:"Trust this sender",trustSenderHint:"Treat e-mails from {domain} as a known sender from now on",trustQuestion:"Trust {domain}? This e-mail failed the sender checks, and anyone can send e-mail that claims to come from {domain}. Its e-mails waiting here will be added as they are.",trustConfirm:"Trust {domain}",trustedSenderNote:"You trust {domain}, but this e-mail failed the sender checks. Make sure it's genuine before you accept it.",trustDone:"Trusted {domain}.",trustDoneWith:"Trusted {domain}: {parts}.",trustAddedOne:"added 1 e-mail",trustAddedMany:"added {count} e-mails",trustRecheckOne:"reading 1 e-mail again",trustRecheckMany:"reading {count} e-mails again",trustKeptOne:"1 still needs review",trustKeptMany:"{count} still need review",listAnd:"{list} and {last}",unreadOne:"Couldn't read 1 e-mail",unreadMany:"Couldn't read {count} e-mails",unreadFrom:"{unread}, from {senders}.",unreadOthers:"others",unreadUnknownOne:"an unknown sender",unreadUnknownMany:"unknown senders",unreadHint:"Parcels tried each one several times over a few days. Try again reads them now; Dismiss leaves them unread.",unreadNewest:"Newest received {date}",unreadRetryHint:"Read these e-mails again now",unreadDismissHint:"Leave these e-mails unread. Parcels won't try them again.",retryDoneWith:"Tried again: {parts}.",retryNothing:"No e-mails were waiting to be read again.",retryReadOne:"read 1 e-mail",retryReadMany:"read {count} e-mails",retryFailedOne:"1 still couldn't be read",retryFailedMany:"{count} still couldn't be read",retryGoneOne:"1 is no longer in the mailbox",retryGoneMany:"{count} are no longer in the mailbox",senderChecks:"Sender check details",failedChecks:"Checks the AI answer failed",aiNotes:"Notes on the AI answer",aiNotesHint:"What Parcels changed in the answer while checking it. These aren't failed checks.",checkHeaders:"Authentication headers",checkServers:"Servers, in order",checkNoServer:"(no name)",checkOriginals:"Renamed by the mail provider",checkUsed:"Header used",checkUsedNone:"None",checkUsedHeader:"Header {n}",checkNoResult:"none",ignoreSender:"Ignore this sender",ignoreSenderHint:"Skip e-mails from {domain} from now on",ignoreQuestion:"Ignore every e-mail from {domain}? Parcels stops reading its e-mails, including news about parcels already added, and removes its e-mails from Needs review and Filtered. You can stop ignoring it under Filtered.",ignoreConfirm:"Ignore {domain}",dismissKnownHint:"Remove only this e-mail. Parcels keeps reading the other e-mails from {domain}.",dismissFreeMailHint:"Remove only this e-mail. Anyone can send e-mail from {domain}, so Parcels can't trust or ignore it.",ignoredSenders:"Ignored senders",ignoredSendersHint:"Parcels doesn't read e-mails from these senders. Stop ignoring one to read its recent e-mails again.",stopIgnoring:"Stop ignoring",stopIgnoringLabel:"Stop ignoring {domain}",unignoreDone:"Stopped ignoring {domain}. Parcels reads its recent e-mails again.",ignoreDone:"Parcels now ignores {domain}. You can stop ignoring it under Filtered.",restore:"Restore",clear:"Clear",clearHint:"Remove this e-mail from the list. It won't be read again.",clearAll:"Clear all",clearAllQuestion:"Clear all filtered e-mails? They won't be read again.",aiQueueOne:"1 e-mail waiting for the local AI",aiQueueMany:"{count} e-mails waiting for the local AI",aiQueueMinutes:"{queue}, about {minutes} min",aiQueueHours:"{queue}, about {hours} h",fieldKind:"Type",fieldMerchant:"Merchant",fieldCarrier:"Carrier",fieldTrackingNumber:"Tracking number",fieldTrackingNumbers:"Tracking numbers",fieldOrderNumbers:"Order numbers",fieldReference:"Shipment reference",fieldEtaStart:"Expected from",fieldEtaEnd:"Expected until",fieldWindowStart:"Time window from",fieldWindowEnd:"Time window until",fieldPickupPoint:"Pickup point",fieldPickupCode:"PIN or pickup code",fieldItems:"Items",fieldPrivate:"Private (only the owners can see it)",fieldReturnReminder:"Remind everyone 2 days before the return window closes",fieldReportReminder:"Remind everyone before the last day to report a problem",returnBy:"Return by",reportBy:"Report a problem by",returnLastDay:"last day",returnOneDayLeft:"1 day left",returnDaysLeft:"{count} days left",returnTypicalHint:"Typical for this shop; its own terms decide.",reportTypicalHint:"The marketplace's time to report a problem with the item, from its delivery; its own terms decide.",hintList:"Separate with commas or new lines.",hintItems:"One per line.",carrierAuto:"Detect automatically",carrierUnknown:"Unknown",details:"Parcel details",status:"Status",sinceDate:"since {date}",reportedDate:"reported {date}",dateNotKnown:"Date not known",dateNotKnownInline:"date not known",dayTimeNotKnown:"{day}, time not known",carrier:"Delivered by",notKnownYet:"Not known yet",trackOnline:"Track on the carrier's site",opensInNewTab:"(opens in a new tab)",trackingNumber:"Tracking number",copy:"Copy",copyTrackingNumber:"Copy the tracking number",copied:"Copied.",copyFailed:"Couldn't copy automatically. The number is selected, so you can copy it yourself.",merchant:"Merchant",seller:"Sold by",parcelAppName:"Name in the Parcel app",orders:"Orders",references:"Shipment reference",items:"Items",expected:"Expected",nextAttempt:"Next attempt",timeWindow:"Time window",pickupPoint:"Pickup point",collectBy:"Collect by",pickupCode:"PIN or pickup code",packagesInShipment:"Packages",showPackage:"Show package {name}",showParcel:"Show parcel {name}",parcelId:"Parcel ID",delivered:"Delivered",timeline:"Timeline",noTimeline:"No events yet.",provisional:"Provisional",provisionalHint:"Made from an order e-mail. It's completed when the shipping e-mail arrives.",archived:"Archived",private:"Private",loadingDetails:"Loading details\u2026",detailsError:"Couldn't load the details: {message}",retry:"Try again",notFound:"This parcel no longer exists.",aiNotice:"Found by the local AI. Check the details, then confirm them.",aiFilledNotice:"Some details were filled in by the local AI. Check them, then confirm.",confirm:"Confirm",confirmLabel:"Confirm the details the local AI found",confirmFilledLabel:"Confirm the details the local AI filled in",mergedNotice:"Merged automatically ({reason}). Check that it's one parcel.",mergedNoticeNoReason:"Merged automatically. Check that it's one parcel.",mergedNoticeItems:"Merged automatically ({reason}), though its e-mails list different items. Check that it's one parcel.",mergedNoticeNoReasonItems:"Merged automatically, though its e-mails list different items. Check that it's one parcel.",inferredNotice:"Probably delivered: another parcel from this shop was delivered around the expected day. Undo if it hasn't arrived.",inferredQuietNotice:"Probably delivered: no news for three weeks. Undo if it hasn't arrived.",inferredShipmentNotice:"Probably delivered: another package of this shipment was delivered. Undo if it hasn't arrived.",markDelivered:"Mark delivered",editDate:"Edit date",checkAgain:"Check again",checkingAgain:"Checking\u2026",checkAgainHint:"Read this parcel's e-mails again, and let the local AI look for what's missing",checkAgainReadOne:"Read 1 e-mail again.",checkAgainReadMany:"Read {count} e-mails again.",checkAgainGoneOne:"1 e-mail is no longer in the mailbox.",checkAgainGoneMany:"{count} e-mails are no longer in the mailbox.",checkAgainFailedOne:"1 e-mail couldn't be downloaded or read; try again later.",checkAgainFailedMany:"{count} e-mails couldn't be downloaded or read; try again later.",checkAgainNoEmails:"This parcel has no e-mails to read again.",checkAgainQueuedOne:"The local AI is checking 1 e-mail.",checkAgainQueuedMany:"The local AI is checking {count} e-mails.",checkAgainSuggest:"What it finds waits under Needs review.",checkAgainAuto:"What it finds is added to this parcel.",checkAgainNothingForAi:"There was nothing for the local AI to fill in.",checkAgainAiOff:"The local AI is off.",mergeWith:"Merge with\u2026",split:"Split\u2026",archive:"Archive",actions:"Actions",mergeIntro:"Choose the parcel to merge into this one. Likely matches come first.",mergeChoose:"Parcel",mergeConfirm:"Merge",mergeChooseFirst:"Choose a parcel first.",mergeSearch:"Search",mergeSearchPlaceholder:"Shop, item, order, number or carrier",mergeShowOlder:"Show older ({count})",mergeNoMatch:"No parcel matches the search.",noMergeCandidates:"There are no other parcels to merge with.",amazonTracking:"Amazon's tracking: delivered {when}",amazonTrackingAt:"Amazon's tracking: delivered {when} \xB7 {place}",amazonRulesOut:"Amazon's tracking rules this out: delivered at another time",amazonPointsElsewhere:"Amazon's tracking points to another package",numberTail:"No. {tail}",orderTail:"Order {tail}",splitIntro:"Choose what to move to a new parcel.",splitConfirm:"Split off",splitHint:"Choose at least one, but not all of them.",archiveQuestion:"Archive this parcel? It no longer counts as active.",dateEndBeforeStart:"The end date is before the start date.",dateEndWithoutStart:"Set a start date too.",windowEndBeforeStart:"The time window must end after it starts.",actionFailed:"That didn't work: {message}",dayAtTime:"{day} at {time}",originsTitle:"E-mails ({count})",originsAndUpdatesTitle:"E-mails and updates ({count})",originsHint:"What each e-mail and source said and added to this parcel, oldest first.",originEmail:"E-mail",originEdits:"Changed by hand",factShop:"Shop: {name}",factSeller:"Sold by {name}",factSentBy:"Sent by {name}",factShipment:"Shipment {n}/{total}",factCarrierNumber:"{carrier} No. {tail}",factReference:"Reference {tail}",factPickup:"Pickup: {place}",factName:"Name: {name}",originItems:"Items",originAiAll:"read by the local AI",originAiPart:"partly read by the local AI",originRepeats:"{count} more from {sender}",originRepeatsLatest:"latest: {said}",moveToNewParcel:"Move to a new parcel",moveToNewParcelLabel:"Move to a new parcel: {row}",removeFromParcels:"Remove from Parcels",removeFromParcelsLabel:"Remove from Parcels: {row}",splitBlockedNothingLeft:"Can't move: nothing else would be left in this parcel.",splitBlockedShared:"Can't move: it shares the tracking number or shipment with other e-mails here.",splitBlockedOther:"Can't move this one to a new parcel.",movedNotice:"Moved to a new parcel.",movedBackNotice:"Moved back into this parcel.",mergeUndoneNotice:"Merge undone.",removedNotice:"Removed from Parcels. It's listed under Filtered in Needs review.",removedGoneNotice:"Removed from Parcels. Nothing else was left in this parcel, so it's gone. Undo reads the e-mail again.",restoredNotice:"Restored. The e-mail was read again.",restoredElsewhereNotice:"Restored. The e-mail was read again into another parcel.",restoredReviewNotice:"Restored. The e-mail is no longer in the mailbox, so it waits under Needs review.",restoredNoParcelNotice:"Restored. The e-mail was read again, but it isn't part of a parcel now. Look under Needs review.",showOtherParcel:"Show",showOtherParcelLabel:"Show that parcel",removedFromParcel:"Removed from a parcel",addTitle:"Add parcel",addSubmit:"Add",trackingRequired:"Enter a tracking number.",trackingInvalid:"Enter a tracking number of 5 to 40 letters and digits, with at least one digit.",returnBadge:"Return",privateReturn:"Private return",returnTo:"Return to {merchant}",returnPlain:"Return",returnPickup:"Return pickup",returnPickedUp:"Return picked up",returnReceived:"Received by the shop",returnStarted:"Return started",pickupOn:"pickup {date}",pickedUpOn:"picked up {date}",returnStartedOn:"started {date}",receivedByShopLabel:"received by the shop",pickupRuleEmail:"date from the e-mail",pickupRuleNextWorkingDay:"the e-mail says the next working day",pickupRuleAssumed:"usually the working day after the e-mail",returnDetails:"Return details",pickup:"Pickup",returnStartedDay:"Started",returnCarrier:"Carrier",returnSentBackFrom:"Original delivery",returnEmails:"E-mails",returnId:"Return ID",returnNotFound:"This return no longer exists.",returnHint:"Items you send back to a shop. Their parcel keeps its delivery; the return shows on its pickup day.",returnPickedUpAt:"Picked up",markPickedUp:"Mark picked up",undoPickedUpLabel:"Undo marking the return to {title} picked up",removeReturn:"Remove",removeReturnQuestion:"Remove this return? Its e-mails won't be read again, and a delivery worked out only from it is undone.",inferredReturnNotice:"Probably delivered: you're sending its items back. Undo if it hasn't arrived."},Un={ordered:"Ordered",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",exception:"Problem with delivery",ready_for_pickup:"Ready for pickup",returned:"Returned to sender",cancelled:"Cancelled"},zn={neighbour:"with a neighbour",mailbox:"in the mailbox",door:"at the door",reception:"at reception",garage:"in the garage",locker:"in a locker"},Ct={order:"Order confirmation",shipped:"Shipped",in_transit:"In transit",out_for_delivery:"Out for delivery",delivered:"Delivered",attempted:"Delivery attempted",ready_for_pickup:"Ready for pickup",delayed:"Delayed",customs:"Held at customs",return:"Returned to sender",customer_return:"Return pickup",cancelled:"Cancelled",code:"Delivery code",not_parcel:"Not about a parcel",unknown:"Unknown"},Bn={parser:"E-mail",ai:"Local AI",manual:"Added by hand",seventeentrack:"17TRACK",parcelapp:"Parcel app",inferred:"Inferred from another delivery",inferred_return:"Inferred from a return",inferred_shipment:"Inferred from another package",quiet:"No news for three weeks"},Wn={unknown_sender:"Unknown sender",not_aligned:"The sender's domain isn't authenticated (DKIM/DMARC)",no_auth_header:"No authentication results in the e-mail",untrusted_authserv:"Authentication results from an unknown server",multiple_auth_results:"More than one set of authentication results, so it can't tell which is real",low_confidence:"Not sure about the details",unknown_format:"Unknown e-mail format",ai_suggestion:"Read by the local AI",ai_fill:"The local AI found details the parser missed",ai_unavailable:"The local AI wasn't available",ai_timeout:"The local AI took too long on this e-mail",ai_rejected:"The local AI's answer didn't pass the checks",restored:"Moved back from Filtered"},jn={not_a_mapping:"The answer isn't a JSON object. Nothing in it is used.",kind_invalid:"The kind is missing, or isn't a kind Parcels knows. Nothing in the answer is used.",merchant_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',carrier_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',order_numbers_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',eta_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_start_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',window_end_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_point_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',pickup_code_cut:'A value is as long as its cap, so the model was cut off. The value is dropped. Items are never dropped for it: a cut item ends with "\u2026".',tracking_numbers_invalid:"The field is neither a list nor a text.",order_numbers_invalid:"The field is neither a list nor a text.",items_invalid:"The field is neither a list nor a text.",tracking_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",order_numbers_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",items_too_many:"More than 20 tracking numbers, 10 order numbers or 10 items. The rest are dropped.",tracking_invalid:"A tracking number isn't text, isn't 4 to 40 letters and digits (spaces, dashes and dots aside), or fails its carrier's format or check digit.",tracking_not_in_email:"A tracking number isn't in the e-mail, nor a miscopy of exactly one number in it.",tracking_is_order:"A tracking number is the order number: the e-mail labels it so, or the AI also gave it as an order number and its format doesn't name its carrier.",tracking_is_pickup_code:"The e-mail writes a tracking number only as a delivery or pickup code.",tracking_is_other_number:"The e-mail labels a tracking number as a phone, tax or bank number.",order_invalid:"An order number isn't text, has more than 60 characters, or doesn't have 3 to 40 letters and digits, at least one of them a digit.",order_not_in_email:"An order number isn't in the e-mail, nor a miscopy of exactly one number in it.",order_is_part:"An order number is only part of longer, hyphen- or slash-joined numbers, and not exactly one of them can be an order number.",order_is_tracking:"A tracking number whose format names its carrier was also given as an order number, which the e-mail calls it.",order_is_pickup_code:"The e-mail writes an order number only as a delivery or pickup code.",pickup_code_invalid:"The pickup code isn't text, has more than 20 characters, or isn't 3 or more letters and digits, spaces and hyphens aside.",pickup_code_not_in_email:"The pickup code isn't in the e-mail.",pickup_code_is_number:"The pickup code equals a tracking or order number.",pickup_point_invalid:"The pickup point isn't plain text, or has more than 120 characters.",merchant_invalid:"The merchant isn't plain text, or has more than 60 characters.",item_invalid:"An item isn't plain text.",carrier_unknown:"The carrier isn't text, or isn't a carrier Parcels knows.",carrier_not_in_email:"The carrier didn't send the e-mail, and the e-mail neither names it nor has a number whose format identifies it as that carrier's.",eta_start_unparsed:"A date can't be read.",eta_end_unparsed:"A date can't be read.",eta_start_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_out_of_range:"A date isn't between 2 days before and 60 days after the day the e-mail arrived.",eta_end_before_start:"The last delivery day is before the first.",eta_not_delivery_date:"The date overlaps no delivery date in the e-mail, and it had passed when the e-mail arrived or the e-mail gives it as another date: a deadline, or an order, shipping, offer or replaced date.",eta_not_in_text:"The e-mail has no date, weekday or span at all. A delivery today, in an out-for-delivery e-mail, is allowed.",eta_is_mail_day:"In an order or shipping e-mail, the date is the day the e-mail arrived, and no delivery phrase in its subject or text gives that day, nor a sentence saying the customer receives the parcel that day.",window_start_unparsed:"A time can't be read.",window_end_unparsed:"A time can't be read.",window_end_before_start:"The time window doesn't end after it starts.",window_without_date:"A time window comes without a date.",not_parcel_has_tracking:"The answer says the e-mail isn't about a parcel, but gives a tracking number, or the e-mail has one whose format identifies it."},Kn={tracking_added_by_detector:"Parcels' own detector added a tracking number that the e-mail writes.",pickup_code_from_text:"The e-mail's only delivery or pickup code was used, as the answer gave none that the e-mail writes.",item_recommended:"Products the e-mail lists only under Buy again or Recommended for you were dropped.",item_is_number:"An item that was the parcel's tracking or order number, code or reference was dropped.",item_is_carrier_label:"In a carrier's e-mail, an item that only names the sender, the carrier or the shipper was dropped, such as Envios Exemplo in your Envios Exemplo package.",item_placeholder:"A generic placeholder given as an item, such as Item 1, was dropped.",item_fragment:"Pieces of a promotion or a footer given as items, such as Recomende or e ganhe, were dropped.",kind_from_text:"The e-mail's words give a different status from the answer's, and theirs was used.",out_for_delivery_not_today:"Out for delivery, with a later delivery date and no such words in the e-mail, was read as in transit.",eta_dropped_for_kind:"A date was dropped, as no delivery is pending in e-mails of this kind.",eta_from_text:"The date by the e-mail's delivery words was used, as the answer gave another date or none.",order_moved_to_tracking:"An order number was the parcel's tracking number: in a carrier's e-mail, or given as both, as a number whose format names its carrier, while the e-mail doesn't call it an order.",order_from_text:"An order number was taken as the e-mail writes it: the whole joined number, or a miscopy repaired.",tracking_from_text:"A miscopied tracking number was replaced by the e-mail's own.",merchant_is_carrier:"The shop given was this e-mail's carrier, so it was dropped.",carrier_unproven:"The shop, such as Amazon, was given as the carrier without proof that it delivers, so the carrier was left empty.",merchant_from_sender_name:"A shop given as a domain was named from the sender's name.",merchant_from_text:"A shop given as a domain was named from a line of the e-mail.",pickup_point_not_pickup:"An address the e-mail doesn't give as a pickup point was dropped.",pickup_point_generic:"A generic pickup point, such as a branch, was dropped."},Gn={same_number:"same tracking number",same_merchant_eta:"same shop and delivery date",same_merchant_day:"same shop, delivered on the expected day",same_merchant_domain:"the shop's tracked shipment followed its order",same_order:"same order",same_reference:"same shipment reference",amazon_tracking:"Amazon's tracking matches the carrier's times",parcel_switch:"the Parcel app switched Amazon's tracking to the carrier's number",relay:"the shop relayed the carrier's news"};function p(t,e){return t.replace(/\{(\w+)\}/g,(r,n)=>Object.hasOwn(e,n)?String(e[n]):r)}var Co=/^Validation error:\s*/;function qn(t){return t.replace(Co,"").trim()||t.trim()}function J(t){if(typeof t=="string"&&t.trim())return qn(t);if(t&&typeof t=="object"){let e=t.message;if(typeof e=="string"&&e.trim())return qn(e);let r=t.code;if(typeof r=="string"&&r.trim())return r}return i.unknownError}var Po=["a[href]","button:not([disabled])","input:not([disabled]):not([type='hidden'])","select:not([disabled])","textarea:not([disabled])","[tabindex]:not([tabindex='-1'])"].join(",");function Lo(t){return[...t.querySelectorAll(Po)].filter(e=>!e.closest("[hidden], [inert]")&&e.getClientRects().length>0)}function Vn(t,e){if(t.key!=="Tab"||t.altKey||t.ctrlKey||t.metaKey)return;let r=Lo(e),n=r[0],s=r[r.length-1];if(!n||!s){t.preventDefault(),e.focus();return}let a=e.getRootNode().activeElement,d=a instanceof HTMLElement&&e.contains(a)&&a!==e;t.shiftKey&&(!d||a===n)?(t.preventDefault(),s.focus()):!t.shiftKey&&(!d||a===s)&&(t.preventDefault(),n.focus())}var Io="parcels-error",Yn="parcels-open-parcel",Qn="parcels-open-return",ae=class extends se{static properties={hass:{attribute:!1},_open:{state:!0},_busy:{state:!0},_error:{state:!0}};_returnFocus=null;_pressedBackdrop=!1;_hadFocus=!1;_session=0;constructor(){super(),this.hass=void 0,this._open=!1,this._busy=!1,this._error=null}render(){return l`<dialog
      aria-labelledby="dialog-title"
      @close=${this._onClose}
      @keydown=${this._onKeyDown}
      @pointerdown=${this._onPointerDown}
      @click=${this._onClick}
    >
      ${this._open?this.renderContent():c}
    </dialog>`}renderContent(){return c}canLightDismiss(){return!this._busy}dialogClosed(){}handleEscape(){return!1}get isOpen(){return this._open}async showDialog(e){this._session+=1,this._returnFocus=e,this._open=!0,this._busy=!1,this._error=null,await this.updateComplete;let r=this._dialog();!r||!this._open||!this.isConnected||(r.open||r.showModal(),this.focusInDialog("[data-autofocus]"))}closeDialog(){let e=this._dialog();e?.open&&e.close(),this._finishClose(!0)}focusInDialog(e){this.renderRoot.querySelector(`dialog ${e}`)?.focus()}async focusAfterRender(e){await this.updateComplete,this._open&&this.focusInDialog(e)}async runAction(e,r,n){if(this._busy)return;let s=this._session;this._busy=!0,this._error=null;try{await e(),this._open&&this._session===s&&r?.()}catch(o){let a=p(i.actionFailed,{message:J(o)});this._open&&this._session===s?n?n(a):this._error=a:this.dispatchEvent(new CustomEvent(Io,{detail:a}))}finally{this._session===s&&(this._busy=!1)}}disconnectedCallback(){super.disconnectedCallback(),this._finishClose(!1)}willUpdate(e){this._hadFocus=this._open&&!!this.shadowRoot?.activeElement}updated(e){this._hadFocus&&this._open&&!this.shadowRoot?.activeElement&&this.focusInDialog("[data-autofocus]"),this._hadFocus=!1}_dialog(){return this.renderRoot.querySelector("dialog")}_finishClose(e){if(!this._open)return;let r=this._returnFocus;this._returnFocus=null,this._open=!1,this._busy=!1,this._error=null,this._pressedBackdrop=!1,this.dialogClosed(),e&&r?.()}_onClose(e){let r=e.currentTarget;e.target===r&&!r.open&&this._finishClose(!0)}_onKeyDown(e){if(e.key==="Escape"&&this.handleEscape()){e.preventDefault(),e.stopPropagation();return}Vn(e,e.currentTarget)}_onPointerDown(e){this._pressedBackdrop=e.target===e.currentTarget}_onClick(e){let r=this._pressedBackdrop&&e.target===e.currentTarget;this._pressedBackdrop=!1,r&&this.canLightDismiss()&&this.closeDialog()}};var Oo=/^(\d{4})-(\d{2})-(\d{2})$/,No=/^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)(?:[.,](\d+))?(Z|[+-]\d{2}(?::?\d{2})?)?$/i,Mo=[31,28,31,30,31,30,31,31,30,31,30,31];function Do(t){return t%4===0&&t%100!==0||t%400===0}function Fo(t,e){return e===2&&Do(t)?29:Mo[e-1]??0}function It(t){if(typeof t!="string")return null;let e=Oo.exec(t);if(!e)return null;let r=Number(e[1]),n=Number(e[2]),s=Number(e[3]);return n<1||n>12||s<1||s>Fo(r,n)?null:{year:r,month:n,day:s}}function W(t){return It(t)!==null}function Pt(t){let e=It(t);if(!e)throw new RangeError(`Not a YYYY-MM-DD date: ${t}`);return e}function Lt({year:t,month:e,day:r}){let n=e<=2?t-1:t,s=Math.floor(n/400),o=n-s*400,a=(e+9)%12,d=Math.floor((153*a+2)/5)+r-1,u=o*365+Math.floor(o/4)-Math.floor(o/100)+d;return s*146097+u-719468}function Ho(t){let e=t+719468,r=Math.floor(e/146097),n=e-r*146097,s=Math.floor((n-Math.floor(n/1460)+Math.floor(n/36524)-Math.floor(n/146096))/365),o=n-(365*s+Math.floor(s/4)-Math.floor(s/100)),a=Math.floor((5*o+2)/153),d=o-Math.floor((153*a+2)/5)+1,u=a<10?a+3:a-9;return{year:s+r*400+(u<=2?1:0),month:u,day:d}}function Uo({year:t,month:e,day:r}){return`${String(t).padStart(4,"0")}-${String(e).padStart(2,"0")}-${String(r).padStart(2,"0")}`}function ee(t,e){return Uo(Ho(Lt(Pt(t))+e))}function j(t,e){return Lt(Pt(e))-Lt(Pt(t))}function zo(t){return((Lt(Pt(t))+3)%7+7)%7}function be(t){return ee(t,-zo(t))}function Xn(t){return Array.from({length:7},(e,r)=>ee(t,r))}function y(t,e){return t<e?-1:t>e?1:0}function Jn(t,e){return y(t,e)>=0?t:e}function N(t){if(typeof t!="string")return null;let e=No.exec(t.trim());if(!e)return null;let[,r,n,s,o]=e;if(!r||!n||!W(r))return null;let a=s?`.${s.slice(0,3).padEnd(3,"0")}`:"",d="Z";if(o&&o.toUpperCase()!=="Z"){let h=o.slice(1).replace(":","").padEnd(4,"0");d=`${o[0]}${h.slice(0,2)}:${h.slice(2,4)}`}let u=Date.parse(`${r}T${n}${a}${d}`);return Number.isNaN(u)?null:u}var Zn=new Map;function Bo(t){let e=Zn.get(t);if(!e){let r={calendar:"gregory",numberingSystem:"latn",year:"numeric",month:"2-digit",day:"2-digit"};try{e=new Intl.DateTimeFormat("en-US",{...r,timeZone:t})}catch{e=new Intl.DateTimeFormat("en-US",{...r,timeZone:"UTC"})}Zn.set(t,e)}return e}function L(t,e){if(W(t))return t;let r=N(t);if(r===null)return null;let n="",s="",o="";for(let d of Bo(e).formatToParts(r))d.type==="year"?n=d.value:d.type==="month"?s=d.value:d.type==="day"&&(o=d.value);let a=`${n.padStart(4,"0")}-${s}-${o}`;return W(a)?a:null}function Wo(t){return[...new Set(t)]}function ei(t){return Wo(t.split(/[\n,;]+/).map(e=>e.trim()).filter(Boolean))}function jo(t){return t.split(/\r?\n/).map(e=>e.trim()).filter(Boolean)}var Ko=/[\s\-.\u00ad\u200b-\u200d\u2010-\u2015\u2060\u2212\ufeff]/g,Go=/^[0-9A-Za-z]{9}_\d{1,2}$/;function ti(t){let e=t.replace(Ko,"");return e?Go.test(e)||/^[0-9A-Za-z]{5,40}$/.test(e)&&/\d/.test(e)?null:i.trackingInvalid:i.trackingRequired}function le(t){let e=/^(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?$/.exec((t??"").trim());if(!e)return null;let r=Number(e[1]),n=Number(e[2]);return r>23||n>59?null:`${String(r).padStart(2,"0")}:${String(n).padStart(2,"0")}`}function te(t){let e=t.trim();return e||null}function qo(t,e){return e&&!t?i.dateEndWithoutStart:t&&e&&y(e,t)<0?i.dateEndBeforeStart:null}function Vo(t,e){let r=le(t),n=le(e);return r&&n&&n<=r?i.windowEndBeforeStart:null}function ri(t){return{eta_start:t.eta_start??"",eta_end:t.eta_end??"",window_start:le(t.window_start)??"",window_end:le(t.window_end)??""}}function Ot(t){let e=qo(t.eta_start,t.eta_end);if(e)return{message:e,field:e===i.dateEndWithoutStart?"eta_start":"eta_end"};let r=Vo(t.window_start,t.window_end);return r?{message:r,field:"window_end"}:null}function ni(t,e){return{parcel_id:t,eta_start:te(e.eta_start),eta_end:te(e.eta_end),window_start:le(e.window_start),window_end:le(e.window_end)}}var ii="shipped";function xr(t){return{kind:t?.kind||ii,merchant:t?.merchant??"",carrier:t?.carrier??"",tracking_numbers:(t?.tracking_numbers??[]).join(", "),order_numbers:(t?.order_numbers??[]).join(", "),eta_start:t?.eta_start??"",eta_end:t?.eta_end??"",window_start:le(t?.window_start)??"",window_end:le(t?.window_end)??"",pickup_point:t?.pickup_point??"",pickup_code:t?.pickup_code??"",items:(t?.items??[]).join(`
`),reference:t?.reference??""}}function si(t){return{kind:t.kind.trim()||ii,merchant:te(t.merchant),carrier:te(t.carrier),tracking_numbers:ei(t.tracking_numbers),order_numbers:ei(t.order_numbers),eta_start:te(t.eta_start),eta_end:te(t.eta_end),window_start:le(t.window_start),window_end:le(t.window_end),pickup_point:te(t.pickup_point),pickup_code:te(t.pickup_code),items:jo(t.items),reference:te(t.reference)}}function oi(t){let e=t.tracking_number.trim();if(!e)return null;let r={tracking_number:e},n=te(t.carrier);n&&(r.carrier=n);let s=te(t.merchant);return s&&(r.merchant=s),t.private&&(r.private=!0),r}function Sr(t,e){return t.length>0&&t.length<e}var Yo="https://github.com/fratei/ha-parcels";function M(t,e){customElements.get(t)||customElements.define(t,e)}function ve(t,e,r){let n=window;Array.isArray(n.customCards)||(n.customCards=[]);let s=n.customCards;s.some(o=>o?.type===t)||s.push({type:t,name:e,description:r,preview:!0,documentationURL:Yo})}var D=R`
  :host {
    display: block;
    color: var(--primary-text-color, #212121);
  }
  :host([hidden]),
  [hidden] {
    display: none !important;
  }
  :host([dark]) {
    color-scheme: dark;
  }
  :host(:dir(rtl)) .flip {
    transform: scaleX(-1);
  }

  .header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 12px;
    padding: 12px 16px 8px;
  }
  .title {
    flex: 1 1 auto;
    min-width: 0;
    margin: 0;
    font-size: var(--ha-card-header-font-size, 1.25rem);
    font-weight: 500;
    line-height: 1.3;
    overflow-wrap: anywhere;
  }
  .content {
    padding: 0 16px 16px;
  }
  .header + .content {
    padding-top: 4px;
  }
  .content:first-child {
    padding-top: 16px;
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
    box-sizing: border-box;
    min-height: 36px;
    padding: 0 14px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 18px;
    background: transparent;
    color: var(--primary-color, #03a9f4);
    font-size: 0.875rem;
    font-weight: 500;
    line-height: 1.2;
    cursor: pointer;
    --mdc-icon-size: 18px;
  }
  .btn:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
  }
  .btn.primary {
    border-color: transparent;
    background: var(--primary-color, #03a9f4);
    color: var(--text-primary-color, #fff);
  }
  .btn.primary:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 85%, #000);
  }
  /* Reds that keep 4.5:1: as text on the card, light or dark, and under white text. */
  .btn.danger {
    color: var(--error-color, #db4437);
    color: color-mix(in srgb, var(--error-color, #db4437) 70%, var(--primary-text-color, #212121));
  }
  .btn.danger.primary {
    background: var(--error-color, #db4437);
    background: color-mix(in srgb, var(--error-color, #db4437) 85%, #000);
    color: var(--text-primary-color, #fff);
  }
  .btn.danger.primary:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, var(--error-color, #db4437) 70%, #000);
  }
  .icon-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: none;
    width: 36px;
    height: 36px;
    padding: 0;
    border: none;
    border-radius: 50%;
    background: transparent;
    color: var(--secondary-text-color, #727272);
    cursor: pointer;
    --mdc-icon-size: 20px;
  }
  .icon-btn:hover:not(:disabled, [aria-disabled="true"]) {
    background: color-mix(in srgb, currentColor 12%, transparent);
  }
  .link-btn {
    min-height: 24px;
    padding: 2px 4px;
    border: none;
    border-radius: 4px;
    background: none;
    color: var(--primary-color, #03a9f4);
    font-size: inherit;
    font-weight: 500;
    text-decoration: underline;
    cursor: pointer;
  }
  /* Links styled as buttons: the order page of a shop. */
  a.btn {
    text-decoration: none;
  }
  a.link-btn {
    display: inline-flex;
    align-items: center;
    box-sizing: border-box;
  }
  .btn:disabled,
  .icon-btn:disabled,
  .link-btn:disabled,
  [aria-disabled="true"] {
    opacity: 0.5;
    cursor: default;
  }
  a {
    color: var(--primary-color, #03a9f4);
  }
  :is(button, a, input, select, textarea, [tabindex]):focus-visible {
    outline: 2px solid var(--primary-color, #03a9f4);
    outline-offset: 2px;
  }

  input:not([type="checkbox"]),
  select,
  textarea {
    box-sizing: border-box;
    width: 100%;
    min-height: 40px;
    padding: 8px 10px;
    border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
    border-radius: 8px;
    background: var(--card-background-color, var(--ha-card-background, #fff));
    color: var(--primary-text-color, #212121);
    font: inherit;
  }
  textarea {
    min-height: 80px;
    resize: vertical;
  }
  input[type="checkbox"] {
    flex: none;
    width: 18px;
    height: 18px;
    margin: 0;
    accent-color: var(--primary-color, #03a9f4);
  }
  [aria-invalid="true"] {
    border-color: var(--error-color, #db4437) !important;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .field-label {
    font-size: 0.875rem;
    color: var(--secondary-text-color, #727272);
  }
  .hint {
    margin: 0;
    font-size: 0.8125rem;
    color: var(--secondary-text-color, #727272);
  }
  .check-row {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 36px;
    cursor: pointer;
  }
  .form-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr));
    gap: 12px;
  }
  .form-grid .wide {
    grid-column: 1 / -1;
  }
  .row-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 12px;
  }

  .badge {
    --badge-color: var(--secondary-text-color, #727272);
    display: inline-flex;
    flex: none;
    align-items: center;
    gap: 2px;
    box-sizing: border-box;
    min-height: 18px;
    padding: 0 6px;
    border: 1px solid color-mix(in srgb, var(--badge-color) 55%, transparent);
    border-radius: 9px;
    background: color-mix(in srgb, var(--badge-color) 18%, transparent);
    color: var(--primary-text-color, #212121);
    font-size: 0.6875rem;
    font-weight: 600;
    line-height: 16px;
    white-space: nowrap;
    --mdc-icon-size: 14px;
  }
  .badge.ai {
    --badge-color: var(--purple-color, #926bc7);
  }
  .badge.warning {
    --badge-color: var(--warning-color, #ffa600);
  }
  .badge.info {
    --badge-color: var(--info-color, #039be5);
  }
  /* The returns colour (RETURN_COLOR in returns.ts). */
  .badge.return {
    --badge-color: var(--pink-color, #e91e63);
  }

  .alert {
    --alert-color: var(--info-color, #039be5);
    display: flex;
    align-items: flex-start;
    gap: 8px;
    margin: 8px 0;
    padding: 8px 12px;
    border-inline-start: 4px solid var(--alert-color);
    border-radius: 8px;
    background: color-mix(in srgb, var(--alert-color) 12%, transparent);
    font-size: 0.875rem;
    overflow-wrap: anywhere;
    --mdc-icon-size: 20px;
  }
  .alert.error {
    --alert-color: var(--error-color, #db4437);
  }
  .alert.warning {
    --alert-color: var(--warning-color, #ffa600);
  }
  .alert .grow {
    flex: 1 1 auto;
    min-width: 0;
    align-self: center;
  }
  .alert .btn {
    flex: none;
    overflow-wrap: normal;
  }
  .alert .icon-btn {
    width: 28px;
    height: 28px;
    margin: -4px -6px -4px 0;
  }
  .banners {
    padding: 0 16px;
  }
  .banners:first-child {
    padding-top: 16px;
  }
  .banners .alert {
    margin: 0 0 8px;
  }
  .muted {
    color: var(--secondary-text-color, #727272);
  }
  .empty {
    margin: 0;
    padding: 12px 0;
    color: var(--secondary-text-color, #727272);
    text-align: center;
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    padding: 0;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
    border: 0;
  }
`,je=R`
  .chip {
    --chip-color: var(--secondary-text-color, #727272);
    display: flex;
    flex-direction: column;
    box-sizing: border-box;
    min-width: 0;
    border-inline-start: 4px solid var(--chip-color);
    border-radius: 8px;
    overflow: hidden;
    background: var(--secondary-background-color, #f2f2f2);
    background: color-mix(
      in srgb,
      var(--chip-color) 14%,
      var(--card-background-color, var(--ha-card-background, #fff))
    );
    color: var(--primary-text-color, #212121);
  }
  .chip.cont-before {
    border-start-start-radius: 0;
    border-end-start-radius: 0;
  }
  .chip.cont-after {
    border-start-end-radius: 0;
    border-end-end-radius: 0;
  }
  .chip.returned {
    border-inline-start-style: dashed;
    background: transparent;
    outline: 1px dashed var(--divider-color, rgba(0, 0, 0, 0.12));
    outline-offset: -1px;
  }
  .chip.returned .chip-title {
    color: var(--secondary-text-color, #727272);
    font-weight: 400;
  }
  /* A customer return: its icon says so without the colour; faded once done. */
  .chip.return .ret-icon {
    flex: none;
    color: var(--chip-color);
    --mdc-icon-size: 20px;
  }
  .chip.return.done {
    background: color-mix(
      in srgb,
      var(--chip-color) 6%,
      var(--card-background-color, var(--ha-card-background, #fff))
    );
  }
  .chip-main {
    display: flex;
    align-items: center;
    box-sizing: border-box;
    width: 100%;
    min-width: 0;
    min-height: 40px;
    margin: 0;
    padding: 4px 8px;
    border: none;
    border-radius: 0;
    background: none;
    color: inherit;
    font: inherit;
    text-align: start;
  }
  button.chip-main {
    cursor: pointer;
  }
  button.chip-main:focus-visible {
    outline-offset: -2px;
  }
  button.chip-main:hover {
    background: color-mix(in srgb, var(--chip-color) 12%, transparent);
  }
  .chip-row {
    display: flex;
    flex: 1 1 auto;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .chip-text {
    display: flex;
    flex: 1 1 auto;
    flex-direction: column;
    min-width: 0;
  }
  .chip-flag,
  .chip-title,
  .chip-meta,
  .chip-items {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  /*
   * Why it needs attention ("Late · expected Tue 14"), in a red that keeps
   * 4.5:1 on every chip colour, light or dark.
   */
  .chip-flag {
    font-size: 0.75rem;
    font-weight: 600;
    line-height: 1.3;
    color: var(--primary-text-color, #212121);
    color: color-mix(in srgb, var(--error-color, #db4437) 40%, var(--primary-text-color, #212121));
  }
  .chip-title {
    font-size: 0.875rem;
    font-weight: 500;
    line-height: 1.3;
  }
  .chip-line {
    display: flex;
    align-items: baseline;
    gap: 6px;
    min-width: 0;
  }
  .chip-meta {
    flex: 1 1 auto;
    min-width: 0;
    font-size: 0.75rem;
    line-height: 1.3;
    color: var(--secondary-text-color, #727272);
  }
  .chip-pin {
    flex: none;
    font-size: 0.75rem;
    font-weight: 600;
    line-height: 1.3;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .chip-items {
    font-size: 0.75rem;
    line-height: 1.3;
  }
  .chip-title.unknown,
  .chip-items.unknown {
    color: var(--secondary-text-color, #727272);
    font-style: italic;
    font-weight: 400;
  }
  .chip-items.possibly {
    font-style: italic;
  }
  .cont {
    flex: none;
    color: var(--chip-color);
    font-weight: 700;
  }
  .check {
    flex: none;
    color: var(--success-color, #43a047);
    font-weight: 700;
  }
  .lock {
    flex: none;
    color: var(--secondary-text-color, #727272);
    --mdc-icon-size: 16px;
  }
  .merge-note {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 2px 4px;
    padding: 0 8px 4px;
    font-size: 0.75rem;
    --mdc-icon-size: 14px;
  }
  .merge-note ha-icon {
    color: var(--warning-color, #ffa600);
  }
  .merge-note .merge-label {
    flex: 1 1 auto;
    font-weight: 500;
  }
  .merge-note .merge-detail {
    color: var(--secondary-text-color, #727272);
    font-weight: 400;
    overflow-wrap: anywhere;
  }
`,ye=R`
  dialog {
    /* The screen edges the device keeps for itself (status bar, notch, home
       indicator): Home Assistant's values, which its apps set, else the browser's. */
    --parcels-inset-top: var(--safe-area-inset-top, env(safe-area-inset-top, 0px));
    --parcels-inset-right: var(--safe-area-inset-right, env(safe-area-inset-right, 0px));
    --parcels-inset-bottom: var(--safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
    --parcels-inset-left: var(--safe-area-inset-left, env(safe-area-inset-left, 0px));
    box-sizing: border-box;
    width: min(560px, calc(100vw - 32px - var(--parcels-inset-left) - var(--parcels-inset-right)));
    max-width: none;
    max-height: calc(100vh - 32px - var(--parcels-inset-top) - var(--parcels-inset-bottom));
    max-height: calc(100dvh - 32px - var(--parcels-inset-top) - var(--parcels-inset-bottom));
    padding: 0;
    border: none;
    border-radius: 16px;
    background: var(--ha-dialog-surface-background, var(--mdc-theme-surface, var(--card-background-color, #fff)));
    color: var(--primary-text-color, #212121);
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  }
  dialog[open] {
    display: flex;
    flex-direction: column;
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.45);
  }
  .dialog-header {
    display: flex;
    flex: none;
    align-items: flex-start;
    gap: 8px;
    padding: 16px 12px 8px 24px;
  }
  .dialog-heading {
    flex: 1 1 auto;
    min-width: 0;
  }
  .dialog-title {
    margin: 6px 0 0;
    font-size: 1.25rem;
    font-weight: 500;
    line-height: 1.3;
    overflow-wrap: anywhere;
  }
  .dialog-badges {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-top: 6px;
  }
  .dialog-content {
    flex: 1 1 auto;
    min-height: 0;
    padding: 0 24px 16px;
    overflow: auto;
    overscroll-behavior: contain;
  }
  .dialog-actions {
    display: flex;
    flex: none;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 8px;
    padding: 12px 24px 20px;
    border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
  }
  .dialog-actions .spacer {
    flex: 1 1 auto;
  }
  .dialog-error,
  .dialog-status {
    flex: none;
    padding: 0 24px;
  }
  .dialog-error .alert,
  .dialog-status .alert {
    margin: 0 0 12px;
  }
  .section-title {
    margin: 16px 0 8px;
    font-size: 0.875rem;
    font-weight: 600;
    color: var(--secondary-text-color, #727272);
  }
  /* Full screen on phones, held clear of the edges the device keeps, so that the
     header with the close button and the actions can always be reached. */
  @media (max-width: 600px), (max-height: 500px) {
    dialog {
      width: 100vw;
      height: 100vh;
      height: 100dvh;
      max-height: none;
      margin: 0;
      padding-top: var(--parcels-inset-top);
      padding-right: var(--parcels-inset-right);
      padding-bottom: var(--parcels-inset-bottom);
      padding-left: var(--parcels-inset-left);
      border-radius: 0;
    }
    .dialog-header {
      padding-left: 16px;
    }
    .dialog-content {
      padding: 0 16px 16px;
    }
    .dialog-actions {
      padding: 12px 16px 16px;
    }
    .dialog-error,
    .dialog-status {
      padding: 0 16px;
    }
  }
`;var ai={tracking_number:"",carrier:"",merchant:"",private:!1},Rr=class extends ae{static properties={_form:{state:!0},_missingNumber:{state:!0}};static styles=[D,ye,R`
      form {
        display: flex;
        flex-direction: column;
        gap: 12px;
        padding-top: 8px;
      }
      #tracking-number {
        font-family: var(--code-font-family, monospace);
      }
      .field-error {
        margin: 0;
        font-size: 0.8125rem;
        color: var(--error-color, #db4437);
      }
    `];constructor(){super(),this._form=ai,this._missingNumber=!1}async open(e=null){this._form=ai,this._missingNumber=!1,await this.showDialog(e)}canLightDismiss(){return!1}renderContent(){let e=this._form,r=this._missingNumber;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.addTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <form id="add-form" novalidate @submit=${this._submit}>
          <label class="field">
            <span class="field-label">${i.fieldTrackingNumber}</span>
            <input
              id="tracking-number"
              name="tracking_number"
              required
              autocomplete="off"
              autocapitalize="characters"
              spellcheck="false"
              data-autofocus
              .value=${O(e.tracking_number)}
              aria-invalid=${r?"true":"false"}
              aria-describedby=${r?"tracking-error":c}
              @input=${this._onInput}
            />
          </label>
          ${r?l`<p class="field-error" id="tracking-error">${i.trackingRequired}</p>`:c}
          <label class="field">
            <span class="field-label">${i.fieldCarrier}</span>
            <select name="carrier" @change=${this._onInput}>
              <option value="" ?selected=${e.carrier===""}>${i.carrierAuto}</option>
              ${At().map(n=>l`<option value=${n.id} ?selected=${e.carrier===n.id}>
                    ${n.name}
                  </option>`)}
            </select>
          </label>
          <label class="field">
            <span class="field-label">${i.fieldMerchant}</span>
            <input
              name="merchant"
              autocomplete="off"
              .value=${O(e.merchant)}
              @input=${this._onInput}
            />
          </label>
          <label class="check-row">
            <input
              type="checkbox"
              name="private"
              .checked=${O(e.private)}
              @change=${this._onInput}
            />
            <span>${i.fieldPrivate}</span>
          </label>
        </form>
      </div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      <div class="dialog-actions">
        <button type="button" class="btn" @click=${this.closeDialog}>${i.cancel}</button>
        <button
          type="submit"
          form="add-form"
          class="btn primary"
          aria-disabled=${this._busy?"true":"false"}
        >
          ${i.addSubmit}
        </button>
      </div>
    `}_onInput(e){let r=e.currentTarget,n=r.name,s=r instanceof HTMLInputElement&&r.type==="checkbox"?r.checked:r.value;this._form={...this._form,[n]:s},n==="tracking_number"&&this._missingNumber&&r.value.trim()&&(this._missingNumber=!1)}_submit(e){e.preventDefault();let r=this.hass;if(!r||this._busy)return;let n=oi(this._form);if(!n){this._missingNumber=!0,this.focusAfterRender("#tracking-number");return}this.runAction(()=>Q(r,"add",n),()=>this.closeDialog())}};M("parcels-add-dialog",Rr);function Tr(t){return typeof t=="string"&&t!==""?t:null}function Qo(t){let e=typeof t=="object"&&t!==null?t:{},r=Tr(e.path),n=e.item_names===!0;return r?{path:r,url:Tr(e.url),created:Tr(e.created),item_names:n}:{path:null,url:null,created:null,item_names:n}}function Zo(t,e){return t.path?t.url??`${e.replace(/\/+$/,"")}${t.path}`:null}var Er=class extends ae{static properties={_feed:{state:!0},_asking:{state:!0},_copyState:{state:!0},_status:{state:!0}};static styles=[D,ye,R`
      .dialog-content > p {
        margin: 0 0 12px;
      }
      .dialog-content > .hint {
        margin-bottom: 12px;
      }
      .link-label {
        display: block;
        margin-bottom: 4px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        margin-bottom: 12px;
      }
      .copy-row input {
        flex: 1 1 100%;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty,
      .done:empty {
        display: none;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .how {
        margin: 0 0 12px;
        padding-inline-start: 20px;
        font-size: 0.875rem;
      }
      .how li + li {
        margin-top: 4px;
      }
    `];constructor(){super(),this._feed=null,this._asking=null,this._copyState="idle",this._status=""}async open(e=null){this._reset(),await this.showDialog(e),await this._command("calendar_feed","[data-autofocus]")}dialogClosed(){this._reset()}_reset(){this._feed=null,this._asking=null,this._copyState="idle",this._status=""}_command(e,r,n=""){let s=this.hass;if(!s)return Promise.resolve();let o=null;return this.runAction(async()=>{o=await B(s,e)},()=>{this._feed=Qo(o),this._asking=null,this._copyState="idle",this._status=n,this.focusAfterRender(r)})}renderContent(){let e=this._feed;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">${i.feedTitle}</h2>
        </div>
        <button
          type="button"
          class="icon-btn"
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">
        <p>${i.feedIntro}</p>
        <p class="hint">${i.feedWhat}</p>
        ${e?this._renderItemNames(e):c}
        ${e===null?this._error?c:l`<p class="hint" role="status">${i.feedLoading}</p>`:e.path?this._renderLink(e):l`<p class="hint">${i.feedPrivacy}</p>`}
        <p class="hint done" role="status">${this._status}</p>
      </div>
      ${this._error?l`<div class="dialog-error">
              <div class="alert error" role="alert">
                <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
                <span class="grow">${this._error}</span>
              </div>
            </div>`:c}
      ${this._asking?this._renderAsking(this._asking):c}
      <div class="dialog-actions">${this._renderActions(e)}</div>
    `}_renderItemNames(e){return e.item_names?l`<div class="alert" data-item-names>
          <ha-icon icon="mdi:information-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${i.feedItemsOn}</span>
        </div>`:l`<p class="hint" data-item-names>${i.feedItemsOff}</p>`}_renderLink(e){let r=typeof location>"u"?"":location.origin,n=Zo(e,r)??"";return l`
      <label class="field-label link-label" for="feed-link">${i.feedLink}</label>
      <div class="copy-row">
        <input
          id="feed-link"
          readonly
          spellcheck="false"
          .value=${n}
          @focus=${s=>s.currentTarget.select()}
        />
        <button type="button" class="btn primary" data-copy data-autofocus @click=${this._copy}>
          <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.feedCopy}
        </button>
        <span class="copy-status hint" role="status">
          ${this._copyState==="copied"?i.feedCopied:this._copyState==="failed"?i.feedCopyFailed:""}
        </span>
      </div>
      ${e.url?c:l`<div class="alert warning">
              <ha-icon icon="mdi:alert-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${i.feedNoUrl}</span>
            </div>`}
      <p class="hint">${i.feedPrivacy}</p>
      <h3 class="section-title">${i.feedHowTitle}</h3>
      <ul class="how">
        <li>${i.feedHowApple}</li>
        <li>${i.feedHowGoogle}</li>
        <li>${i.feedHowOutlook}</li>
      </ul>
      <p class="hint">${i.feedReach}</p>
    `}_renderAsking(e){let r=e==="reset";return l`<div class="dialog-status">
      <div class="alert warning" role="group" aria-labelledby="feed-ask">
        <span class="grow" id="feed-ask"
          >${r?i.feedResetAsk:i.feedDeleteAsk}</span
        >
        <button type="button" class="btn" data-ask-cancel @click=${this._cancelAsking}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class=${r?"btn primary":"btn danger primary"}
          data-ask-confirm
          aria-disabled=${this._busy?"true":"false"}
          @click=${r?this._resetLink:this._deleteLink}
        >
          ${r?i.feedReset:i.feedDelete}
        </button>
      </div>
    </div>`}_renderActions(e){let r=this._busy?"true":"false";return e?.path?l`<button
          type="button"
          class="btn danger"
          data-ask="delete"
          aria-disabled=${r}
          @click=${()=>this._ask("delete")}
        >
          ${i.feedDelete}
        </button>
        <button
          type="button"
          class="btn"
          data-ask="reset"
          aria-disabled=${r}
          @click=${()=>this._ask("reset")}
        >
          ${i.feedReset}
        </button>
        <span class="spacer"></span>
        <button type="button" class="btn" @click=${this.closeDialog}>${i.close}</button>`:l`<button type="button" class="btn" @click=${this.closeDialog}>
        ${i.close}
      </button>
      ${e?l`<button
              type="button"
              class="btn primary"
              data-create
              data-autofocus
              aria-disabled=${r}
              @click=${this._createLink}
            >
              ${i.feedCreate}
            </button>`:c}`}_ask(e){this._busy||(this._asking=e,this._status="",this.focusAfterRender("[data-ask-cancel]"))}handleEscape(){return this._asking===null?!1:(this._cancelAsking(),!0)}_cancelAsking(){let e=this._asking;this._asking=null,e&&this.focusAfterRender(`[data-ask="${e}"]`)}_createLink(){this._command("calendar_feed/create","[data-copy]")}_resetLink(){this._command("calendar_feed/reset","[data-copy]",i.feedResetDone)}_deleteLink(){this._command("calendar_feed/delete","[data-create]",i.feedDeleteDone)}async _copy(e){let r=e.currentTarget,n=this.renderRoot.querySelector("#feed-link"),s=n?.value;if(!s)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(s),this._copyState="copied";return}catch{}n.focus(),n.select();let o=!1;try{o=document.execCommand("copy")}catch{o=!1}this._copyState=o?"copied":"failed",o&&r.focus()}};M("parcels-feed-dialog",Er);function Xo(t){try{return Intl.DateTimeFormat.supportedLocalesOf([t]),t}catch{return"en"}}function Jo(){let t=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return t==="h11"||t==="h12"}function Ke(t,e){let r=Xo(t?.locale?.language||t?.language||"en"),n=t?.locale?.time_format,s;n==="12"?s=!0:n==="24"?s=!1:n==="system"&&(s=Jo());let o=t?.locale?.time_zone==="local"?void 0:e||t?.config?.time_zone||void 0;return{language:r,hour12:s,timeZone:o}}var li=new Map;function de(t,e,r){let n=e.hour!==void 0||e.timeStyle!==void 0,s={...e,timeZone:r?"UTC":t.timeZone};n&&t.hour12!==void 0&&(s.hour12=t.hour12);let o=JSON.stringify([t.language,s]),a=li.get(o);if(!a){try{a=new Intl.DateTimeFormat(t.language,s)}catch{a=new Intl.DateTimeFormat(t.language,{...s,timeZone:void 0})}li.set(o,a)}return a}function Mt(t){let e=It(t);return e?new Date(Date.UTC(e.year,e.month-1,e.day)):null}var Dt={weekday:"short",day:"numeric",month:"short"},di={day:"numeric",month:"short",year:"numeric"},we={dateStyle:"medium"};function x(t,e,r=Dt){let n=Mt(t);return n?de(e,r,!0).format(n):t}var ea={weekday:"short",day:"numeric"},ta=/^en(?:-|$)/;function ci(t,e){let r=Mt(t);if(!r)return t;let n=de(e,ea,!0);if(ta.test(n.resolvedOptions().locale)){let s=n.formatToParts(r),o=s.find(d=>d.type==="weekday")?.value,a=s.find(d=>d.type==="day")?.value;if(o&&a)return`${o} ${a}`}return n.format(r)}function A(t,e,r,n=Dt){let s=Mt(t),o=Mt(e);return!s||!o?[t,e].filter(Boolean).join(" \u2013 "):t===e?de(r,n,!0).format(s):de(r,n,!0).formatRange(s,o)}function Nt(t,e){let r=/^(\d{1,2}):(\d{2})/.exec(t);if(!r)return t;let n=new Date(Date.UTC(1970,0,1,Number(r[1]),Number(r[2])));return de(e,{hour:"numeric",minute:"2-digit"},!0).format(n)}function K(t,e,r){return t&&e?`${Nt(t,r)}\u2013${Nt(e,r)}`:t?p(i.windowFrom,{time:Nt(t,r)}):e?p(i.windowUntil,{time:Nt(e,r)}):null}function F(t,e){if(!t)return"";let r=N(t);return r===null?t:de(e,{dateStyle:"medium",timeStyle:"short"},!1).format(r)}var ra={hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"};function na(t,e){return t%1e3!==0?!1:de({language:"en-GB",hour12:void 0,timeZone:e},ra,!1).formatToParts(t).every(n=>n.type==="literal"||n.value==="00")}function re(t,e){let r=t?N(t):null;if(r===null)return"";let n=de(e,Dt,!1).format(r);return na(r,e.timeZone)?n:p(i.dayAtTime,{day:n,time:de(e,{timeStyle:"short"},!1).format(r)})}function V(t,e,r=Dt){let n=t?N(t):null;return n===null?"":p(i.dayTimeNotKnown,{day:de(e,r,!1).format(n)})}function ke(t){if(typeof t!="string")return null;let e=t.trim();return e||null}function ui(t){let e=t.trim();if(!/^[a-z0-9]+(?:[_-][a-z0-9]+)*$/.test(e))return e;let r=e.replace(/[_-]+/g," ");return r.charAt(0).toUpperCase()+r.slice(1)}function at(t,e){let r=ke(e);return r?Object.hasOwn(t,r)?t[r]??r:ui(r):""}function T(t){let e=ke(t.carrier_name);if(e)return e;let r=ke(t.carrier);return!r||r==="other"?null:Object.hasOwn(me,r)?Hn(r):ui(r)}function S(t){return t.restricted?i.privateParcel:ke(t.merchant)??ke(t.name)??T(t)??ke(t.tracking_number)??i.unnamedParcel}function pi(t){let e=ke(t.name);return e&&!t.restricted&&e!==S(t)?e:null}function mi(t){return t.eta_source==="parcelapp"?De(t.eta_source):null}function G(t){return at(Un,t)}function lt(t){return at(Ct,t)}function De(t){return at(Bn,t)}function hi(t){switch(t.inferred_reason){case"quiet":return i.inferredQuietNotice;case"return":return i.inferredReturnNotice;case"shipment":return i.inferredShipmentNotice;default:return i.inferredNotice}}function fi(t){return at(Wn,t)}function Ar(t,e){let r=ke(e);return r&&Object.hasOwn(t,r)?t[r]??null:null}function gi(t){return Ar(Kn,t)}function _i(t){return Ar(jn,t)}function bi(t){return Ar(zn,t)}function Ft(t){return at(Gn,t)}var $e={weekday:"short",day:"numeric",month:"short",year:"numeric"};function vi(t,e){let r=G(t.status),n=t.status==="attempted"&&t.status_reported?i.reportedDate:i.sinceDate;if(t.status_undated){let s=t.status_timeless?V(t.status_time,e,we):"";return`${r} \xB7 ${s?p(n,{date:s}):i.dateNotKnownInline}`}return t.status_time?`${r} \xB7 ${p(n,{date:F(t.status_time,e)})}`:r}function yi(t,e){let r;if(t.delivered_undated)r=t.delivered_timeless&&V(t.delivered_at,e,we)||i.dateNotKnown;else if(t.delivered_at)r=F(t.delivered_at,e);else return null;let n=bi(t.left_at);return n?`${r} \xB7 ${n}`:r}function wi(t,e,r){let n=t.next_attempt;return n&&n>=e?x(n,r,$e):null}function ki(t,e){return t.collect_by?x(t.collect_by,e,$e):null}var $i=["neighbour","mailbox","door","reception","garage","locker"],Ht=["window_missed","late","stuck","delayed"];function Cr(t,e){let r=[],n=new Map;for(let s of t){let o=e(s),a=o===null?void 0:n.get(o);if(a){a.push(s);continue}let d=[s];r.push(d),o!==null&&n.set(o,d)}return r}function Pr(t,...e){return t.restricted||t.shipment_group===null?null:JSON.stringify([t.shipment_group,t.status,...e])}function Ge(t,e){return t.id<e.id?-1:t.id>e.id?1:0}function Ut(t){return Cr(t,e=>Pr(e)).map(e=>{let r=[...e].sort(Ge);return{parcel:e.reduce((n,s)=>Ge(s,n)<0?s:n),members:r}})}function ia(t){return t.reduce((e,r)=>r!==null&&(e===null||r<e)?r:e,null)}function sa(t){return t.reduce((e,r)=>r!==null&&(e===null||r>e)?r:e,null)}function oa(t){let e=s=>Ht.indexOf(s.reason),r=new Set,n=[];for(let s of t.flatMap(o=>o.attention).sort((o,a)=>e(o)-e(a)))r.has(s.reason)||(r.add(s.reason),n.push(s));return n}function xi(t,e){return e.length<2?t:{...t,window_start:ia(e.map(r=>r.window_start)),window_end:sa(e.map(r=>r.window_end)),ai:e.some(r=>r.ai),ai_filled:e.some(r=>r.ai_filled),private:e.some(r=>r.private),has_code:e.some(r=>r.has_code),pickup_code:aa(e),items:la(t,e),auto_merged:e.find(r=>r.auto_merged)?.auto_merged??null,inferred:e.some(r=>r.inferred),awaiting_number:e.some(r=>r.awaiting_number),attention:oa(e)}}function aa(t){let e=new Set;for(let r of t){let n=r.pickup_code?.trim();n&&e.add(n)}return e.size>0?[...e].join(", "):null}function la(t,e){let r=[...t.items],n=new Set(r);for(let s of e)for(let o of s.items)n.has(o)||(n.add(o),r.push(o));return r}function Si(t,e){let r=e.shipment_group;if(r===null||e.restricted)return[];let n=t.filter(s=>s.shipment_group===r&&!s.restricted).sort((s,o)=>(s.tracking_number??"").localeCompare(o.tracking_number??"","en",{numeric:!0})||Ge(s,o));return n.length>1?n:[]}var zt="var(--secondary-text-color, #727272)",Ri="var(--info-color, #039be5)",da="var(--warning-color, #ffa600)",ca="var(--success-color, #43a047)",Ti="var(--error-color, #db4437)",ua="var(--purple-color, #926bc7)",Ei={ordered:zt,shipped:Ri,in_transit:Ri,out_for_delivery:da,delivered:ca,attempted:Ti,exception:Ti,ready_for_pickup:ua,returned:zt,cancelled:zt};function dt(t){return Object.hasOwn(Ei,t)?Ei[t]:zt}var pa=new Set(["delivered","returned","cancelled"]);function Fe(t){return!pa.has(t)}function I(t){let e=W(t.eta_start)?t.eta_start:null,r=W(t.eta_end)?t.eta_end:null,n=e??r;return n?{start:n,end:r&&y(r,n)>=0?r:n}:null}function ce(t){return Fe(t.status)}function Bt(t,e){let r=N(t.status_time),n=N(e.status_time);return r!==n?r===null?1:n===null?-1:n-r:t.id<e.id?-1:t.id>e.id?1:0}function ma(t){return(t.status==="attempted"||t.status==="exception")&&N(t.status_time)!==null}function Li(t){return t.filter(e=>ce(e)&&!e.archived&&I(e)===null&&!ma(e)).sort(Bt)}var ha=7,fa=9999;function Ai(t){return t.replace(/[^0-9a-z]/gi,"").toUpperCase()}function Ci(t){return t.merchant?.trim().toLowerCase()??""}function Ii(t,e){let r=t.delivered_undated&&!t.delivered_timeless;return t.status!=="delivered"||t.inferred||r?null:L(t.delivered_at,e)}function Pi(t,e){let r=Ii(t,e);if(r)return{start:r,end:r};let n=I(t);if(n)return n;let s=L(t.delivered_at??t.status_time,e);return s?{start:s,end:s}:null}function Oi(t,e,r){let n=(s,o)=>{let a=Ii(s,r),d=L(o.shipped_at??o.ordered_at,r);return a!==null&&d!==null&&y(a,d)<0};return n(t,e)||n(e,t)}function Lr(t,e,r){let n=Pi(t,r),s=Pi(e,r);return!n||!s?fa:y(n.end,s.start)<0?j(n.end,s.start):y(s.end,n.start)<0?j(s.end,n.start):0}function Ir(t,{timeZone:e}){let r=new Set(t.order_numbers.map(Ai).filter(Boolean)),n=Ci(t),s=o=>o.order_numbers.some(a=>r.has(Ai(a)))?0:n&&Ci(o)===n?1:2;return(o,a)=>s(o)-s(a)||+!ce(o)-+!ce(a)||Lr(t,o,e)-Lr(t,a,e)||Bt(o,a)}function ga(t,{today:e,timeZone:r}){if(t.archived||t.status==="cancelled")return!0;if(ce(t))return!1;let n=L(t.delivered_at??t.status_time,r);return n!==null&&j(n,e)>ha}function Ni(t,e,r,n=new Set){let s=[],o=[];for(let d of t){if(d.id===e.id||d.restricted)continue;(ga(d,r)||Oi(e,d,r.timeZone)?o:s).push(d)}s.sort(Ir(e,r)),o.sort(Bt);let a=(d,u)=>Number(n.has(d.id))-Number(n.has(u.id));return{likely:s.sort(a),older:o.sort(a)}}function Mi(t,e,r){return e.has(t)?"ruled_out":r.has(t)?"elsewhere":null}function Di(t,e){let r=e.toLowerCase().split(/\s+/).filter(Boolean);return r.length?t.filter(n=>{let s=[n.merchant,T(n),n.tracking_number,...n.order_numbers,...n.items].filter(Boolean).join(" ").toLowerCase();return r.every(o=>s.includes(o))}):[...t]}function Fi(t){let e=new Map;for(let r of t??[]){let n=e.get(r.parcel.id)??[];for(let s of r.candidates)n.some(o=>o.id===s.id)||n.push(s);e.set(r.parcel.id,n)}return e}function Or(t,e){let r=[],n=new Set,s=(o,a,d)=>{n.has(a.id)||(n.add(a.id),r.push({suggestionId:o.id,parcel:a,candidateId:d,reason:o.reason}))};for(let o of t??[])if(o.parcel.id===e)for(let a of o.candidates)s(o,a,a.id);else o.candidates.some(a=>a.id===e)&&s(o,o.parcel,e);return r}function Hi(t,e,{timeZone:r}){let n=s=>Lr(t,s.parcel,r);return e.filter(s=>!Oi(t,s.parcel,r)).sort((s,o)=>n(s)-n(o)||Bt(s.parcel,o.parcel))}function Ui(t,e,r){return Or(t,e).map(n=>n.parcel).filter(n=>n.id!==r&&!n.archived&&!n.restricted&&n.status!=="cancelled"&&n.status!=="returned"&&(n.items.length>0||n.order_numbers.length>0))}function _a(t){let e=t.length>1,r=t.some(n=>n.candidateId===n.parcel.id);return t.length&&t.every(n=>n.reason==="same_reference")?r?i.possibleHintShipment:e?i.possibleHintStemMany:i.possibleHintStemOne:t.length&&t.every(n=>n.reason==="amazon_tracking")?r?e?i.possibleHintAmazonDeliveryMany:i.possibleHintAmazonDeliveryOne:e?i.possibleHintAmazonMany:i.possibleHintAmazonOne:t.length&&t.every(n=>n.reason==="same_order")?e?i.possibleHintSameOrderMany:i.possibleHintSameOrderOne:r?e?i.possibleHintDeliveryMany:i.possibleHintDeliveryOne:e?i.possibleHintOrderMany:i.possibleHintOrderOne}var ba=new Set(["same_reference","amazon_tracking","same_order"]);function zi(t){let e=new Map;for(let r of t){let n=ba.has(r.reason)?r.reason:"",s=e.get(n);s?s.push(r):e.set(n,[r])}return[...e.values()].map(r=>({hint:_a(r),matches:r}))}function Wi(t,e,r){return e?.kind==="delivered"||e?.kind==="returned"||e?.kind==="late"?null:K(t.window_start,t.window_end,r)}var ji={day:"numeric",month:"short"};function Ki(t,e){return t?.kind!=="late"||!t.expected?null:j(t.expected,t.from)<=6?ci(t.expected,e):x(t.expected,e,ji)}function va(t,e){let r=Ki(t,e);return r&&p(t?.since?i.lateSince:i.lateExpected,{date:r})}function ya(t,e){let r=Ki(t,e);return r&&p(t?.since?i.lateSinceLabel:i.lateExpectedLabel,{date:r})}function Gi(t,e,r,n){let s=n?ya(e,r):va(e,r);if(s)return s;let o=t.attention[0];switch(o?.reason){case"window_missed":{let a=K(o.window_start,o.window_end,r);return a?p(n?i.windowMissedAtLabel:i.windowMissedAt,{window:a}):n?i.windowMissedLabel:i.windowMissed}case"late":{if(!o.expected)return i.lateGroup;let a=x(o.expected,r,ji),d=o.since?n?i.lateSinceLabel:i.lateSince:n?i.lateExpectedLabel:i.lateExpected;return p(d,{date:a})}case"stuck":return Hr(o.days);case"delayed":return i.delayed;default:return null}}function qi(t,e,r){return Gi(t,e??null,r,!1)}function Vi(t){return!t.restricted&&T(t)===null}function Yi(t){return t!==void 0&&t>1?p(i.packages,{count:String(t)}):null}function Dr(t){return t.restricted?null:ct(t.merchant)??ct(t.name)}function qe(t){return t.restricted?i.privateParcel:Dr(t)??i.unknownSeller}function Fr(t){if(t.restricted)return null;let e=ct(t.pickup_code);return e?p(i.pin,{code:e}):null}function Qi(t,e){let r=e.placement??null,n=[],s=T(t);if(s&&n.push(s),e.showStatus){let u=G(t.status);u&&n.push(u)}let o=Yi(e.count);o&&n.push(o),e.showRange&&r&&r.from!==r.to&&n.push(A(r.from,r.to,e.locale));let a=Wi(t,r,e.locale);a&&n.push(a);let d=e.showEstimate?Zi(t):null;return d&&n.push(Wt(d,e.locale)),Vi(t)&&n.push(i.carrierNotKnown),n.join(" \xB7 ")}function Zi(t){return t.restricted||I(t)!==null?null:t.estimate}var wa=/^\d{1,3}\s*[x×]\s+/i,ka=/\s*(?:[,;(|[]|\s[-–—]\s)/,Bi=8;function ct(t){if(typeof t!="string")return null;let e=t.replace(/\s+/g," ").trim();return e||null}function Xi(t){let e=t.replace(wa,""),r=e.search(ka);return(r>0?e.slice(0,r):e).trim()||t}function Ji(t){let e=Xi(t).split(" ").slice(0,3);for(;e.length>1&&e.join(" ").length>24;)e.pop();return e.join(" ")}function $a(t){let e=Xi(t).split(" "),r=e[0]??t;return r.length<4&&e.length>1?`${r} ${e[1]}`:r}function xe(t){if(t.restricted)return null;let e=(t.items??[]).map(ct).filter(s=>s!==null);if(e.length===0)return null;if(e.length===1)return e[0]??null;let r=e.map(e.length===2?Ji:$a),n=r.slice(0,Bi);return r.length>Bi&&n.push("\u2026"),`${p(i.itemsCount,{count:String(e.length)})} \xB7 ${n.join(", ")}`}function es(t){let e=(t.items??[]).map(ct).filter(s=>s!==null),r=e[0];if(t.restricted||r===void 0)return null;let n=Ji(r);return e.length>1?p(i.itemsMore,{name:n,count:String(e.length-1)}):n}function ts(t){let e=t.length===1?t[0]:void 0;if(e!==void 0){let n=xe(e);return n?p(i.possibly,{items:n}):null}let r=[...new Set(t.map(es).filter(n=>n!==null))];return r.length?p(i.possibly,{items:r.join(i.possiblyOr)}):null}function rs(t,e){let{locale:r}=e,n=e.placement??null,s=Gi(t,n,r,!0),o=s?[s,qe(t)]:[qe(t)],a=Yi(e.count);a&&o.push(a);let d=T(t);d?o.push(p(i.carrierIs,{carrier:d})):Vi(t)&&o.push(i.carrierNotKnownLabel);let u=G(t.status),h=n?x(n.from,r):"";switch(n?.kind){case"delivered":o.push(p(i.deliveredOn,{date:h}));break;case"returned":o.push(p(i.returnedOn,{date:h}));break;case"pickup":o.push(p(i.readyForPickupSince,{date:h}));break;case"status":o.push(p(i.statusOn,{status:u,date:h}));break;case"late":u&&o.push(u);break;case"eta":u&&o.push(u),o.push(p(i.expectedOn,{date:A(n.from,n.to,r)}));break;default:{u&&o.push(u);let f=n?null:Zi(t);f&&o.push(p(i.estimatedOn,{date:A(f.start,f.end,r)}));break}}let g=Wi(t,n,r);g&&o.push(g);let m=xe(t);if(m?o.push(m):e.possibly&&!t.restricted&&o.push(e.possibly),!t.restricted){t.ai?o.push(i.aiBadgeLabel):t.ai_filled&&o.push(i.aiFilledLabel),t.auto_merged&&o.push(i.autoMergedLabel),t.inferred&&o.push(i.inferredLabel),t.awaiting_number&&o.push(i.awaitingNumberLabel);let f=Fr(t);f?o.push(f):t.has_code&&o.push(i.hasCode)}return(t.private||t.restricted)&&o.push(i.privateLabel),e.continuesBefore&&o.push(i.continuesBefore),e.continuesAfter&&o.push(i.continuesAfter),o.join(", ")}function He(t){let e=t?.trim();if(!e)return null;if(e.length<=6)return e;let r=e.replace(/[^0-9a-z_]/gi,""),n="",s=0;for(let o=r.length-1;o>=0&&s<5;o-=1){let a=r.charAt(o);n=a+n,a!=="_"&&(s+=1)}return`\u2026${n.replace(/^_+/,"")}`}var Nr=3;function xa(t){let e=t.restricted?[]:t.senders??[];if(!e.length)return null;let r=e.slice(0,Nr).map(n=>{let s=n.source!=="email",o=n.count<=1,a=s?o?i.candidateUpdate:i.candidateUpdates:o?i.candidateEmail:i.candidateEmails;return p(a,{count:String(n.count),name:n.name})});return e.length>Nr&&r.push(p(i.candidateMore,{count:String(e.length-Nr)})),r.join(", ")}function Sa(t){let e=t.restricted?[]:t.senders??[],r=n=>n.source!=="email";return e.length&&e.every(r)?i.trackingNoItems:e.some(n=>n.carrier)&&e.every(n=>n.carrier||r(n))?i.carrierEmailsNoItems:i.itemsNotKnown}function Ra(t,e){let r=t.delivered_at??t.status_time,n=t.delivered_at?t.delivered_undated:t.status_undated,s=t.delivered_at?t.delivered_timeless:t.status_timeless;if(n)return s&&V(r,e)||i.dateNotKnownInline;if(!t.inferred){let d=re(r,e);if(d)return d}let o=e.timeZone??Intl.DateTimeFormat().resolvedOptions().timeZone,a=L(r,o);return a?A(a,a,e):null}function ut(t,e){let r=t.amazon_tracking;if(!r)return null;let n=r.timeless?V(r.delivered,e):re(r.delivered,e);return n?r.place?p(i.amazonTrackingAt,{when:n,place:r.place}):p(i.amazonTracking,{when:n}):null}function Ve(t,e){let r=[G(t.status)];if(ce(t)){let a=I(t);r.push(a?A(a.start,a.end,e):null,K(t.window_start,t.window_end,e))}else r.push(Ra(t,e));let n=[T(t)??i.carrierNotKnown],s=He(t.tracking_number);s&&n.push(p(i.numberTail,{tail:s}));let o=He(t.order_numbers[0]);return o&&n.push(p(i.orderTail,{tail:o})),{title:qe(t),when:r.filter(Boolean).join(" \xB7 "),carrier:n.join(" \xB7 "),items:xe(t),emails:xa(t),noItems:Sa(t)}}function pt(t,e){let r=Ve(t,e);return[r.title,r.items,r.carrier,r.when].filter(Boolean).join(" \xB7 ")}var Mr=3;function ns(t){let e=t.slice(0,Mr).map(r=>{let n=es(r)??qe(r),s=He(r.order_numbers[0]);return s?p(i.couldAlsoBeOrder,{items:n,tail:s}):n});return e.length?(t.length>Mr&&e.push(p(i.candidateMore,{count:String(t.length-Mr)})),p(i.couldAlsoBe,{list:e.join("; ")})):null}var is="var(--pink-color, #e91e63)",Ye="mdi:package-up",Ta={email:i.pickupRuleEmail,next_working_day:i.pickupRuleNextWorkingDay,assumed:i.pickupRuleAssumed};function ss(t){let e=t?.replace(/\s+/g," ").trim();return e||null}function Se(t,e){return t.received||t.picked_up!==null||y(t.day,e)<0}function os(t,e){return!t.restricted&&t.pickup!==null&&!Se(t,e)}function as(t,e){return!t.restricted&&t.picked_up!==null&&!t.received&&y(t.day,e)>=0}function ne(t){return t.restricted?i.privateReturn:ss(t.merchant)??i.unknownSeller}function Ur(t){return t?Ta[t]:null}function ls(t){return t.restricted?null:T(t)}function mt(t,e){return t.received?i.returnReceived:t.picked_up!==null?i.returnPickedUp:t.pickup===null?i.returnStarted:Se(t,e)?i.returnPickedUp:i.returnPickup}function ds(t,e){let r=mt(t,e),n=ls(t);return n?`${r} \xB7 ${n}`:r}function cs(t,e,r){let n=t.restricted?null:ss(t.merchant),s=[t.restricted?i.privateReturn:n?p(i.returnTo,{merchant:n}):i.returnPlain],o=x(t.day,e),a=t.picked_up===null?"":re(t.picked_up,e);if(a)s.push(p(i.pickedUpOn,{date:a}));else if(t.pickup===null)s.push(p(i.returnStartedOn,{date:o}));else if(Se(t,r))y(t.day,r)<=0&&s.push(p(i.pickedUpOn,{date:o}));else{s.push(p(i.pickupOn,{date:o}));let h=Ur(t.pickup_rule);h&&s.push(h)}t.received&&s.push(i.receivedByShopLabel);let d=ls(t);d&&s.push(p(i.carrierIs,{carrier:d}));let u=xe(t);return u&&s.push(u),(t.private||t.restricted)&&s.push(i.privateLabel),s.join(", ")}function us(t,e){return t.filter(r=>r.parcel_ids.includes(e))}function Te(t,e){let r=L(t.status_time,e.timeZone);switch(t.status){case"cancelled":return null;case"delivered":{let o=L(t.delivered_at,e.timeZone)??r;return o?{kind:"delivered",from:o,to:o}:null}case"returned":return r?{kind:"returned",from:r,to:r}:null;case"ready_for_pickup":{let o=r??e.today;return{kind:"pickup",from:o,to:Jn(o,e.today)}}default:break}let{today:n}=e,s=I(t);return s?!t.archived&&y(s.end,n)<0?{kind:"late",from:n,to:n,expected:s.end}:{kind:"eta",from:s.start,to:s.end}:(t.status==="attempted"||t.status==="exception")&&r?!t.archived&&y(r,n)<0?{kind:"late",from:n,to:n,expected:r,since:!0}:{kind:"status",from:r,to:r}:null}function jt(t){return t.type==="parcel"?t.parcel.id:`return:${t.ret.id}`}function Re(t){return t.type==="parcel"&&t.placement.kind==="late"}function ps(t){return t.window_start??t.window_end??"~"}function ht(t,e){return t<e?-1:t>e?1:0}function Ea(t,e){return ht(ps(t.parcel),ps(e.parcel))||ht(S(t.parcel).toLowerCase(),S(e.parcel).toLowerCase())||ht(t.parcel.id,e.parcel.id)}function Aa(t,e){return ht(ne(t.ret).toLowerCase(),ne(e.ret).toLowerCase())||ht(t.ret.id,e.ret.id)}function Ca(t,e){let r=t.startCol-e.startCol||Number(Re(e))-Number(Re(t))||e.endCol-e.startCol-(t.endCol-t.startCol)||(t.type===e.type?0:t.type==="parcel"?-1:1);return r||(t.type==="parcel"&&e.type==="parcel"?Ea(t,e):t.type==="return"&&e.type==="return"?Aa(t,e):0)}function ms(t,e,r,n,s=[]){let o=Xn(e),a=ee(e,6),d=[];for(let m of t){if(m.archived&&!n.showArchived)continue;let f=Te(m,r);!f||y(f.to,e)<0||y(f.from,a)>0||d.push({type:"parcel",parcel:m,members:[m],placement:f,startCol:Math.max(0,j(e,f.from)),endCol:Math.min(6,j(e,f.to)),continuesBefore:y(f.from,e)<0,continuesAfter:y(f.to,a)>0,lane:0})}let u=Cr(d,m=>Pr(m.parcel,m.placement.kind,m.placement.from,m.placement.to,m.placement.expected??"",m.placement.since?"since":"")).map(m=>({...m.reduce((_,b)=>Ge(b.parcel,_.parcel)<0?b:_),members:m.map(_=>_.parcel).sort(Ge)}));for(let m of s){if(m.archived&&!n.showArchived||y(m.day,e)<0||y(m.day,a)>0)continue;let f=j(e,m.day);u.push({type:"return",ret:m,day:m.day,startCol:f,endCol:f,continuesBefore:!1,continuesAfter:!1,lane:0})}u.sort(Ca);let h=[];for(let m of[...u.filter(Re),...u.filter(f=>!Re(f))]){let f=o.map((b,E)=>E).slice(m.startCol,m.endCol+1),_=h.find(b=>f.every(E=>!b[E]));_||(_=o.map(()=>!1),h.push(_));for(let b of f)_[b]=!0;m.lane=h.indexOf(_)}let g=o.map((m,f)=>u.filter(_=>_.startCol<=f&&f<=_.endCol).sort((_,b)=>_.lane-b.lane));return{start:e,end:a,days:o,items:u,lanes:h.length,perDay:g,busy:g.map(m=>m.length>0)}}function Kt(t,e){return t.attention.length>0||Te(t,e)?.kind==="late"}function hs(t,e){let r=new Set;for(let n of t)Kt(n,e)&&r.add(n.shipment_group??n.id);return r.size}function fs(t,e,r){let n=new Set,s=null;for(let o of t){let a=Te(o,r);!a||y(a.from,e)<=0||!Kt(o,r)||(n.add(o.shipment_group??o.id),(s===null||y(a.from,s)<0)&&(s=a.from))}return s===null?null:{count:n.size,first:s}}function Hr(t){return t===null?i.stuckNoDays:t===1?i.stuckOne:p(i.stuckDays,{count:String(t)})}function gs(t,e){switch(t.reason){case"window_missed":{let r=K(t.window_start,t.window_end,e);return r?p(i.noticeWindowMissed,{window:r}):i.windowMissedLabel}case"late":{if(!t.expected)return i.lateGroup;let r=x(t.expected,e,$e);return p(t.since?i.noticeLateSince:i.noticeLate,{date:r})}case"stuck":{let r=Hr(t.days),n=re(t.last_news,e);return n?p(i.noticeStuck,{stuck:r,when:n}):p(i.noticeStuckNoWhen,{stuck:r})}case"delayed":{let r=re(t.at,e);return r?p(i.noticeDelayed,{when:r}):i.noticeDelayedNoWhen}}}function Wt(t,e,r){return p(i.estimated,{date:A(t.start,t.end,e,r)})}function Pa({low:t,high:e}){return t!==e?p(i.estimateDayRange,{low:String(t),high:String(e)}):t===0?i.estimateSameDay:t===1?i.estimateOneDay:p(i.estimateDays,{count:String(t)})}function _s(t,e){let r=String(t.samples),n=T(e)??i.estimateThisCarrier,s=t.scope==="shop_carrier"?p(i.estimateShopCarrier,{count:r,carrier:n}):t.scope==="carrier"?p(i.estimateCarrier,{count:r,carrier:n}):p(i.estimateShop,{count:r}),o=t.basis==="ordered"?i.estimateAfterOrder:i.estimateAfterShipping;return p(i.estimateReason,{deliveries:s,days:Pa(t),after:o})}var Ue=ge(class extends oe{constructor(t){if(super(t),t.type!==q.ATTRIBUTE||t.name!=="class"||t.strings?.length>2)throw Error("`classMap()` can only be used in the `class` attribute and must be the only part in the attribute.")}render(t){return" "+Object.keys(t).filter(e=>t[e]).join(" ")+" "}update(t,[e]){if(this.st===void 0){this.st=new Set,t.strings!==void 0&&(this.nt=new Set(t.strings.join(" ").split(/\s/).filter(n=>n!=="")));for(let n in e)e[n]&&!this.nt?.has(n)&&this.st.add(n);return this.render(e)}let r=t.element.classList;for(let n of this.st)n in e||(r.remove(n),this.st.delete(n));for(let n in e){let s=!!e[n];s===this.st.has(n)||this.nt?.has(n)||(s?(r.add(n),this.st.add(n)):(r.remove(n),this.st.delete(n)))}return P}});function he(t){if(typeof t!="string")return null;let e=t.trim();if(!e)return null;let r;try{r=new URL(e)}catch{return null}return r.protocol!=="https:"||!r.hostname||r.username||r.password?null:r.href}var bs={parcel:/^p_[0-9a-f]{1,64}$/,return:/^ret_[0-9a-f]{1,64}$/};function vs(t){return Object.hasOwn(bs,t)}function ys(t){try{return decodeURIComponent(t.replaceAll("+"," "))}catch{return t}}function ws(t){return t.replace(/^\?/,"").split("&").filter(e=>e!=="")}function ks(t){let e=t.indexOf("=");return ys(e<0?t:t.slice(0,e))}function $s(t){for(let e of ws(t)){let r=ks(e);if(!vs(r))continue;let n=e.indexOf("="),s=n<0?"":ys(e.slice(n+1));if(bs[r].test(s))return{kind:r,id:s}}return null}function xs(t){let e=ws(t),r=e.filter(n=>!vs(ks(n)));return r.length===e.length?t:r.length?`?${r.join("&")}`:""}function Gt(t){return`.chip[data-parcels~="${CSS.escape(t)}"] button.chip-main`}function Ss(t,e,r,n){let s=e?"true":"false";return l`<div class="merge-note">
    <ha-icon icon=${t.icon} aria-hidden="true"></ha-icon>
    <span class="merge-label"
      >${t.label}${t.detail?l` <span class="merge-detail">${t.detail}</span>`:c}</span
    >
    <button
      type="button"
      class="link-btn"
      aria-label=${t.undoLabel}
      aria-disabled=${s}
      @click=${r}
    >
      ${i.undo}
    </button>
    <button
      type="button"
      class="link-btn"
      aria-label=${t.keepLabel}
      aria-disabled=${s}
      @click=${n}
    >
      ${i.keep}
    </button>
  </div>`}function La(t,e,r){let n=r&&(t.tracking_number?.trim()??null)||null;return{title:n?`${e} ${n}`:e,detail:n}}function Ia(t,e,r){let{title:n,detail:s}=e;return Ss({icon:"mdi:call-merge",label:i.autoMerged,detail:s,undoLabel:p(i.undoMergeLabel,{title:n}),keepLabel:p(i.keepMergeLabel,{title:n})},r.busy,()=>r.onUndoMerge(t),()=>r.onKeepMerge(t))}function Oa(t,e,r){let{title:n,detail:s}=e;return Ss({icon:"mdi:package-variant-closed-check",label:i.inferred,detail:s,undoLabel:p(i.undoInferredLabel,{title:n}),keepLabel:p(i.keepInferredLabel,{title:n})},r.busy,()=>r.onUndoInferred(t),()=>r.onKeepInferred(t))}function Na(t,e,r){let{title:n}=e,s=he(t.order_link),o=r.onAddNumber;return l`<div class="merge-note" data-awaiting-number>
    <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
    <span class="merge-label">${i.awaitingNumber}</span>
    ${s?l`<a
          class="link-btn"
          href=${s}
          target="_blank"
          rel="noopener noreferrer"
          aria-label=${`${p(i.openOrderPageLabel,{title:n})} ${i.opensInNewTab}`}
          >${i.openOrderPage}</a
        >`:c}
    ${o?l`<button
          type="button"
          class="link-btn"
          aria-label=${p(i.addTrackingNumberLabel,{title:n})}
          @click=${a=>o(t,a.currentTarget)}
        >
          ${i.addTrackingNumber}
        </button>`:c}
  </div>`}var zr="\xA0";function Qe(t,e){let{locale:r}=e,n=e.placement??null,s=e.members&&e.members.length>1?e.members:[t],o=s.length>1,a=xi(t,s),d=S(a),u=Fr(a),h=xe(a),g=h===null&&!a.restricted?e.possibly??null:null,m=rs(a,{locale:r,placement:n,count:s.length,continuesBefore:e.continuesBefore,continuesAfter:e.continuesAfter,possibly:g}),f=Qi(a,{locale:r,placement:n,count:s.length,showStatus:e.showStatus,showRange:e.showRange,showEstimate:e.showEstimate}),_=qi(a,n,r),b={chip:!0,late:n?.kind==="late",attention:_!==null,"cont-before":e.continuesBefore===!0,"cont-after":e.continuesAfter===!0,returned:a.status==="returned"},E={...e.position,"--chip-color":dt(a.status)},ie=l`<span class="chip-row" aria-hidden=${a.restricted?"true":c}>
    ${e.continuesBefore?l`<span class="cont">‹</span>`:c}
    ${a.status==="delivered"?l`<span class="check">✓</span>`:c}
    <span class="chip-text">
      ${_?l`<span class="chip-flag">${_}</span>`:c}
      <span class=${Ue({"chip-title":!0,unknown:!a.restricted&&Dr(a)===null})}
        >${qe(a)}</span
      >
      <span class="chip-line">
        <span class="chip-meta">${f||zr}</span>
        ${u?l`<span class="chip-pin">${u}</span>`:c}
      </span>
      <span
        class=${Ue({"chip-items":!0,unknown:h===null&&g===null&&!a.restricted,possibly:g!==null})}
        >${h??g??(a.restricted?zr:i.itemsNotKnown)}</span
      >
    </span>
    ${(a.ai||a.ai_filled)&&!a.restricted?l`<span class="badge ai">${i.aiBadge}</span>`:c}
    ${a.has_code&&!u&&!a.restricted?l`<ha-icon class="lock" icon="mdi:dialpad" title=${i.hasCode}></ha-icon>`:c}
    ${a.private||a.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
    ${e.continuesAfter?l`<span class="cont">›</span>`:c}
  </span>`;return a.restricted?l`<div class=${Ue(b)} style=${Y(E)}>
      <div class="chip-main" title=${m}>
        <span class="sr-only">${m}</span>
        ${ie}
      </div>
    </div>`:l`<div
    class=${Ue(b)}
    style=${Y(E)}
    data-parcel-id=${a.id}
    data-parcels=${s.map(C=>C.id).join(" ")}
  >
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${m}
      title=${m}
      @click=${C=>e.onOpen(t,C.currentTarget)}
    >
      ${ie}
    </button>
    ${s.map(C=>{let ze=La(C,d,o);return l`${C.auto_merged?Ia(C,ze,e):c}${C.inferred?Oa(C,ze,e):c}${C.awaiting_number&&!C.restricted?Na(C,ze,e):c}`})}
  </div>`}function Br(t){return`.chip[data-return-id="${CSS.escape(t)}"] button.chip-main`}function qt(t,e){let r=cs(t,e.locale,e.today),n=xe(t),s={chip:!0,return:!0,done:Se(t,e.today)},o={...e.position,"--chip-color":is},a=l`<span class="chip-row" aria-hidden=${t.restricted?"true":c}>
    <ha-icon class="ret-icon" icon=${Ye}></ha-icon>
    <span class="chip-text">
      <span class="chip-title">${ne(t)}</span>
      <span class="chip-line">
        <span class="chip-meta">${ds(t,e.today)}</span>
      </span>
      <span class="chip-items">${n??zr}</span>
    </span>
    ${t.private||t.restricted?l`<ha-icon class="lock" icon="mdi:lock"></ha-icon>`:c}
  </span>`;return t.restricted?l`<div class=${Ue(s)} style=${Y(o)}>
      <div class="chip-main" title=${r}>
        <span class="sr-only">${r}</span>
        ${a}
      </div>
    </div>`:l`<div class=${Ue(s)} style=${Y(o)} data-return-id=${t.id}>
    <button
      type="button"
      class="chip-main"
      aria-haspopup="dialog"
      aria-label=${r}
      title=${r}
      @click=${d=>e.onOpen(t,d.currentTarget)}
    >
      ${a}
    </button>
  </div>`}function Rs(t,e){return e&&!t.restricted&&!t.archived&&ce(t)&&I(t)===null}function Vt(t){return typeof t=="number"&&Number.isInteger(t)&&t>0?t:0}function Wr(t){let e=t!==null&&typeof t=="object"?t:{};return{read:Vt(e.read),queued:Vt(e.queued),gone:Vt(e.gone),failed:Vt(e.failed)}}function Yt(t,e,r){return t<=0?null:t===1?e:p(r,{count:t})}function Ts(t,e){if(t.read+t.gone+t.failed===0)return i.checkAgainNoEmails;let r=[Yt(t.read,i.checkAgainReadOne,i.checkAgainReadMany),Yt(t.gone,i.checkAgainGoneOne,i.checkAgainGoneMany),Yt(t.failed,i.checkAgainFailedOne,i.checkAgainFailedMany)];return t.queued>0?r.push(Yt(t.queued,i.checkAgainQueuedOne,i.checkAgainQueuedMany),e.mode==="suggest"?i.checkAgainSuggest:i.checkAgainAuto):t.read>0&&r.push(e.enabled?i.checkAgainNothingForAi:i.checkAgainAiOff),r.filter(n=>n!==null).join(" ")}function $(t){return typeof t=="object"&&t!==null&&!Array.isArray(t)}function v(t){return typeof t=="string"?t:null}function k(t){return typeof t=="string"?t:""}function H(t){return Array.isArray(t)?t.filter(e=>typeof e=="string"):[]}function w(t){return typeof t=="string"&&t!==""?t:null}function Z(t){return Number.isSafeInteger(t)&&t>0?t:0}function Ma(t){return typeof t=="number"&&Number.isFinite(t)&&t>=0?t:null}function U(t,e){if(!Array.isArray(t))return[];let r=[];for(let n of t){let s=e(n);s!==null&&r.push(s)}return r}function Da(t){return t==="shop"||t==="return"||t==="shipment"||t==="quiet"?t:null}function Fa(t){return $i.includes(t)?t:null}function Ze(t){return W(t)?t:null}function ft(t){return t==="ai"||t==="manual"||t==="seventeentrack"||t==="parcelapp"?t:"parser"}function Ha(t){return typeof t=="string"&&t?ft(t):null}function Ua(t){return!$(t)||!w(t.origin)?null:{origin:k(t.origin),at:k(t.at),reason:k(t.reason)}}function za(t){if(!$(t))return null;let e=w(t.delivered);return e?{delivered:e,timeless:t.timeless===!0,place:w(t.place)}:null}function jr(t){return Number.isSafeInteger(t)&&t>=0?t:null}function Ba(t){return!$(t)||!Ht.includes(t.reason)?null:{reason:t.reason,expected:Ze(t.expected),since:t.since===!0,days:jr(t.days),last_news:w(t.last_news),window_start:w(t.window_start),window_end:w(t.window_end),at:w(t.at)}}function Wa(t){if(!$(t))return null;let e=Ze(t.start),r=Ze(t.end),n=jr(t.low),s=jr(t.high),o=t.basis==="shipped"||t.basis==="ordered"?t.basis:null,a=t.scope==="shop_carrier"||t.scope==="carrier"||t.scope==="shop"?t.scope:null;return!e||!r||r<e||n===null||s===null||n>s||!o||!a?null:{start:e,end:r,low:n,high:s,samples:Z(t.samples),basis:o,scope:a}}function ja(t){if(!$(t))return null;let e=Ze(t.last_day);return e?{last_day:e,typical:t.typical===!0,report:t.report===!0}:null}function Ka(t){if(!$(t))return null;let e=w(t.name);return e?{name:e,source:t.source==="seventeentrack"||t.source==="parcelapp"?t.source:"email",carrier:t.carrier===!0,count:Math.max(1,Z(t.count))}:null}function Qt(t){if(!$(t))return null;let e=w(t.id);return e?{id:e,merchant:v(t.merchant),seller:v(t.seller),name:v(t.name),carrier:v(t.carrier),carrier_name:v(t.carrier_name),tracking_number:v(t.tracking_number),tracking_url:v(t.tracking_url),status:k(t.status),status_time:v(t.status_time),status_undated:t.status_undated===!0,status_timeless:t.status_timeless===!0,eta_start:v(t.eta_start),eta_end:v(t.eta_end),window_start:v(t.window_start),window_end:v(t.window_end),eta_source:Ha(t.eta_source),delivered_at:v(t.delivered_at),delivered_undated:t.delivered_undated===!0,delivered_timeless:t.delivered_timeless===!0,status_reported:t.status_reported===!0,next_attempt:Ze(t.next_attempt),collect_by:Ze(t.collect_by),left_at:Fa(t.left_at),inferred:t.inferred===!0,inferred_reason:Da(t.inferred_reason),delivered_by_hand:t.delivered_by_hand===!0,pickup_point:v(t.pickup_point),pickup_code:v(t.pickup_code),has_code:t.has_code===!0,order_numbers:H(t.order_numbers),references:H(t.references),items:H(t.items),private:t.private===!0,owners:H(t.owners),source:ft(t.source),ai:t.ai===!0,ai_filled:t.ai_filled===!0,auto_merged:Ua(t.auto_merged),provisional:t.provisional===!0,archived:t.archived===!0,origins:H(t.origins),shipment_group:w(t.shipment_group),restricted:t.restricted===!0,senders:U(t.senders,Ka),ordered_at:w(t.ordered_at),shipped_at:w(t.shipped_at),amazon_tracking:za(t.amazon_tracking),awaiting_number:t.awaiting_number===!0,order_link:he(t.order_link),attention:U(t.attention,Ba),estimate:Wa(t.estimate),return_window:ja(t.return_window),return_reminder:t.return_reminder===!0}:null}function Ga(t){return $(t)?{kind:k(t.kind),merchant:v(t.merchant),carrier:v(t.carrier),tracking_numbers:H(t.tracking_numbers),order_numbers:H(t.order_numbers),eta_start:v(t.eta_start),eta_end:v(t.eta_end),window_start:v(t.window_start),window_end:v(t.window_end),pickup_point:v(t.pickup_point),pickup_code:v(t.pickup_code),items:H(t.items),amazon_shipment_id:v(t.amazon_shipment_id),reference:v(t.reference)}:null}function qa(t){if(!$(t))return null;let e=w(t.id);return e?{id:e,created:k(t.created),received:v(t.received),sender:k(t.sender),sender_domain:k(t.sender_domain),sender_org:k(t.sender_org),subject:k(t.subject),mailbox_owner:v(t.mailbox_owner),reason:k(t.reason),authenticated:t.authenticated===!0,trusted_sender:t.trusted_sender===!0,known_sender:t.known_sender===!0,free_mail:t.free_mail===!0,checks:Ya(t.checks),fill:t.fill===!0,errors:Es(t.errors),notes:Es(t.notes),source:t.source==="ai"?"ai":"parser",suggestion:Ga(t.suggestion)}:null}var Va=/^[a-z0-9_]{1,40}$/;function Es(t){if(!Array.isArray(t))return[];let e=t.filter(r=>typeof r=="string"&&Va.test(r));return[...new Set(e)]}function Ya(t){if(!$(t))return null;let e=Z(t.headers),r=t.used;return{headers:e,servers:Array.isArray(t.servers)?t.servers.map(n=>typeof n=="string"?n:""):[],used:Number.isSafeInteger(r)&&r>=0&&r<e?r:null,dkim:k(t.dkim),dmarc:k(t.dmarc),spf:k(t.spf),originals:Z(t.originals)}}function Qa(t){if(!$(t))return null;let e=w(t.id);return e?{id:e,created:k(t.created),received:v(t.received),sender:k(t.sender),sender_domain:k(t.sender_domain),subject:k(t.subject),removed:t.removed===!0}:null}function Za(t){if(!$(t))return null;let e=w(t.id),r=Qt(t.parcel),n=U(t.candidates,Qt);return!e||!r||!n.length?null:{id:e,reason:k(t.reason),merchant:v(t.merchant),day:W(t.day)?t.day:null,parcel:r,candidates:n}}function Xa(t){return t==="suggest"||t==="auto"?t:"off"}function Ja(t,e=Date.now()){let r=$(t)?t:{},n=w(r.time_zone)??"UTC",s=W(r.today)?r.today:L(new Date(e).toISOString(),n)??"1970-01-01";return{user_is_admin:r.user_is_admin===!0,ai_enabled:r.ai_enabled===!0,ai_mode:Xa(r.ai_mode),ai_queue:Z(r.ai_queue),ai_queue_seconds:Ma(r.ai_queue_seconds),dashboard_url:k(r.dashboard_url),seventeentrack:r.seventeentrack===!0,time_zone:n,today:s}}function el(t){let e=$(t)?t:{};return{count:Z(e.count),senders:H(e.senders).filter(Boolean),unnamed:Z(e.unnamed),newest:v(e.newest)}}function As(t){let e=$(t)?t:{};return{read:Z(e.read),failed:Z(e.failed),gone:Z(e.gone)}}function tl(t){if(!$(t))return null;let e=w(t.domain);return e?{domain:e,updated:v(t.updated)}:null}function Cs(t){let e=$(t)?t:{};return{domain:k(e.domain),rechecking:Z(e.rechecking)}}function Ps(t,e=Date.now()){let r=$(t)?t:{};return{parcels:U(r.parcels,Qt),returns:U(r.returns,il),review:U(r.review,qa),merge_suggestions:U(r.merge_suggestions,Za),filtered:U(r.filtered,Qa),ignored_senders:U(r.ignored_senders,tl),unread_emails:el(r.unread_emails),settings:Ja(r.settings,e)}}function rl(t){return t==="email"||t==="next_working_day"||t==="assumed"?t:null}function nl(t){return $(t)?{time:v(t.time),label:k(t.label),source:ft(t.source)}:null}function il(t){if(!$(t))return null;let e=w(t.id);return!e||!W(t.day)?null:{id:e,merchant:v(t.merchant),carrier:v(t.carrier),carrier_name:v(t.carrier_name),tracking_number:v(t.tracking_number),tracking_url:v(t.tracking_url),day:t.day,pickup:W(t.pickup)?t.pickup:null,pickup_rule:rl(t.pickup_rule),started:v(t.started),received:t.received===!0,picked_up:v(t.picked_up),order_numbers:H(t.order_numbers),items:H(t.items),parcel_ids:H(t.parcel_ids),emails:U(t.emails,nl),private:t.private===!0,owners:H(t.owners),archived:t.archived===!0,restricted:t.restricted===!0}}function sl(t){return t==="inferred"||t==="inferred_return"||t==="inferred_shipment"||t==="quiet"?t:ft(t)}function ol(t){return $(t)?{time:k(t.time),status:k(t.status),source:sl(t.source),label:k(t.label),undated:t.undated===!0,timeless:t.timeless===!0}:null}function al(t){return $(t)?{id:k(t.id),merchant:v(t.merchant),number:k(t.number),placed_at:v(t.placed_at),parcel_ids:H(t.parcel_ids)}:null}function ll(t){if(!Array.isArray(t)||t.length!==2)return null;let[e,r]=t.map(Z);return e&&r&&e<=r?[e,r]:null}function dl(t){if(!$(t))return null;let e=w(t.id);return e?{id:e,label:k(t.label),source:ft(t.source),sender_name:w(t.sender_name),name:w(t.name),time:v(t.time),status:w(t.status),kind:w(t.kind),event_time:w(t.event_time),undated:t.undated===!0,timeless:t.timeless===!0,dayless:t.dayless===!0,eta_start:W(t.eta_start)?t.eta_start:null,eta_end:W(t.eta_end)?t.eta_end:null,window_start:w(t.window_start),window_end:w(t.window_end),carrier:w(t.carrier),carrier_name:w(t.carrier_name),tracking_number:w(t.tracking_number),reference:w(t.reference),merchant:w(t.merchant),sent_by:w(t.sent_by),seller:w(t.seller),order_numbers:H(t.order_numbers),items:H(t.items),pickup_point:w(t.pickup_point),shipment:ll(t.shipment),email:t.email===!0,edits:t.edits===!0,part_of:w(t.part_of),split_blocked:w(t.split_blocked)}:null}function Ls(t){if(!$(t))return null;let e=Qt(t.parcel);return e?{parcel:e,timeline:U(t.timeline,ol),orders:U(t.orders,al),origins:U(t.origins,dl),contradicted:U(t.contradicted,w),elsewhere:U(t.elsewhere,w),merged_items_differ:t.merged_items_differ===!0}:null}var cl=6e4;function Ee(t){let e=t?.trim();return e||null}function ul(t,e){let r=[t,...e],n=r.find(u=>u.status||u.kind)??t,s=r.find(u=>u.eta_start||u.window_start||u.window_end)??t,o=r.find(u=>u.carrier||u.carrier_name)??t,a=u=>r.find(h=>h[u]!==null&&h[u]!=="")?.[u]??t[u],d=u=>[...new Set(r.flatMap(h=>h[u]))];return{...t,status:n.status,kind:n.kind,event_time:n.event_time,undated:n.undated,timeless:n.timeless,dayless:n.dayless,eta_start:s.eta_start,eta_end:s.eta_end,window_start:s.window_start,window_end:s.window_end,carrier:o.carrier,carrier_name:o.carrier_name,tracking_number:a("tracking_number"),reference:a("reference"),merchant:a("merchant"),sent_by:a("sent_by"),seller:a("seller"),pickup_point:a("pickup_point"),shipment:a("shipment"),name:a("name"),order_numbers:d("order_numbers"),items:d("items")}}function pl(t){return t.edits?i.originEdits:t.email?Ee(t.sender_name)??Ee(t.label)??i.originEmail:Ee(t.label)??De(t.source)}function ml(t,e){let r=[],s=(t.kind&&t.kind!=="unknown"&&t.kind!=="not_parcel"?lt(t.kind):"")||(t.status?G(t.status):"");if(s){r.push(s);let a=t.event_time?N(t.event_time):null,d=t.time?N(t.time):null;t.undated?r.push(t.timeless&&V(t.event_time,e)||i.dateNotKnownInline):a!==null&&(d===null||Math.abs(a-d)>=cl)&&r.push(re(t.event_time,e))}if(t.eta_start){let a=A(t.eta_start,t.eta_end??t.eta_start,e);r.push(p(i.expectedOn,{date:a}))}let o=K(t.window_start,t.window_end,e);return o&&r.push(o),r.join(" \xB7 ")}function hl(t){let e=[],r=Ee(t.sent_by),n=Ee(t.merchant);r&&e.push(p(i.factSentBy,{name:r})),n&&n!==r&&e.push(p(i.factShop,{name:n}));let s=Ee(t.seller);s&&e.push(p(i.factSeller,{name:s}));for(let g of t.order_numbers){let m=He(g);m&&e.push(p(i.orderTail,{tail:m}))}if(t.shipment){let[g,m]=t.shipment;e.push(p(i.factShipment,{n:String(g),total:String(m)}))}let o=T(t),a=He(t.tracking_number);o&&a?e.push(p(i.factCarrierNumber,{carrier:o,tail:a})):o?e.push(o):a&&e.push(p(i.numberTail,{tail:a}));let d=He(t.reference);d&&e.push(p(i.factReference,{tail:d}));let u=Ee(t.pickup_point);u&&e.push(p(i.factPickup,{place:u}));let h=Ee(t.name);return h&&e.push(p(i.factName,{name:h})),e}function Is(t,e){let r=new Set(t.map(o=>o.id)),n=new Map;for(let o of t)o.part_of&&o.part_of!==o.id&&r.has(o.part_of)&&n.set(o.part_of,[...n.get(o.part_of)??[],o]);let s=[];for(let o of t){if(o.part_of&&o.part_of!==o.id&&r.has(o.part_of))continue;let a=n.get(o.id)??[],d=ul(o,a),u=pl(d),h=null;o.source==="ai"?h="all":a.length&&(h="part"),s.push({ids:[o.id,...a.map(g=>g.id)],lead:o.id,header:u,when:re(o.time,e),said:ml(d,e),facts:hl(d),items:d.items.filter(g=>g.trim()),ai:h,email:o.email,edits:o.edits,splitBlocked:o.split_blocked,sender:`${o.email?"email":o.source}:${u}`})}return s}function Os(t){let e=new Map,r=new Map;for(let o of t){if(!o.email||o.edits)continue;let a=e.get(o.sender),d=[...o.facts,...o.items.map(u=>`\0${u}`)];a&&d.every(u=>a.has(u))&&r.set(o.sender,[...r.get(o.sender)??[],o]),e.set(o.sender,new Set([...a??[],...d]))}let n=new Map;for(let o of r.values())if(o.length>=2)for(let a of o)n.set(a.lead,o);let s=[];for(let o of t){let a=n.get(o.lead);if(!a){s.push({type:"row",row:o});continue}let d=a[a.length-1];d.lead===o.lead&&s.push({type:"repeats",key:d.lead,header:o.header,rows:a,latest:d})}return s}function Ns(t){let e=t.every(r=>r.email)?i.originsTitle:i.originsAndUpdatesTitle;return p(e,{count:String(t.length)})}function Ms(t,e){let r=new Set(e);return t.filter(n=>r.has(n.lead)).flatMap(n=>n.ids)}function Ds(t){switch(t){case null:return null;case"nothing_left":return i.splitBlockedNothingLeft;case"shared_number":case"shared_shipment":return i.splitBlockedShared;default:return i.splitBlockedOther}}function Fs(t,e,r){let n=t.parcels[0];return t.review!==null?{notice:"review",follow:null,show:null}:t.parcels.includes(e)?{notice:"restored",follow:null,show:null}:n===void 0?{notice:"noParcel",follow:null,show:null}:r?{notice:"restored",follow:n,show:null}:{notice:"elsewhere",follow:null,show:n}}var fl={restored:i.restoredNotice,elsewhere:i.restoredElsewhereNotice,review:i.restoredReviewNotice,noParcel:i.restoredNoParcelNotice},Hs={eta_start:"",eta_end:"",window_start:"",window_end:""},gl=6;function _l(t){return t.map((e,r)=>({entry:e,index:r,time:N(e.time)??-1/0})).sort((e,r)=>r.time-e.time||r.index-e.index).map(({entry:e})=>e)}function Kr(t){let e=t.auto_merged;return e?JSON.stringify([t.id,e.origin,e.at]):null}var Gr=class extends ae{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_parcelId:{state:!0},_details:{state:!0},_loading:{state:!0},_loadError:{state:!0},_mode:{state:!0},_copyState:{state:!0},_dateForm:{state:!0},_formError:{state:!0},_numberForm:{state:!0},_numberError:{state:!0},_mergeTarget:{state:!0},_mergeQuery:{state:!0},_mergeOlder:{state:!0},_mergeHint:{state:!0},_splitSelection:{state:!0},_pendingPrivate:{state:!0},_pendingReminder:{state:!0},_checking:{state:!0},_checkStatus:{state:!0},_originsOpen:{state:!0},_openFolds:{state:!0},_originNotice:{state:!0},_settledMerge:{state:!0}};static styles=[D,ye,R`
      .alert-buttons {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 8px;
      }
      .merge-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        min-width: 0;
        margin: 8px 0 0;
        padding: 0;
        border: 0;
      }
      .merge-option {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        cursor: pointer;
      }
      .merge-option:has(input:checked) {
        border-color: var(--primary-color, #03a9f4);
        box-shadow: inset 0 0 0 1px var(--primary-color, #03a9f4);
      }
      .merge-option input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
        accent-color: var(--primary-color, #03a9f4);
      }
      .merge-lines {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .merge-line {
        overflow-wrap: anywhere;
      }
      .merge-line.items {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .merge-hint {
        color: var(--error-color, #db4437);
      }
      .merge-line.ruled-out {
        display: flex;
        align-items: flex-start;
        gap: 4px;
        color: var(--error-color, #db4437);
        --mdc-icon-size: 16px;
      }
      .possible-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .possible-list + .hint {
        margin-top: 12px;
      }
      .possible-item {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .possible-item .merge-lines {
        flex: 1 1 12rem;
      }
      .possible-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }
      .facts {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 8px 0 0;
      }
      .facts > div {
        display: grid;
        grid-template-columns: minmax(6rem, 32%) minmax(0, 1fr);
        gap: 12px;
        align-items: baseline;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .link {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-inline-start: 8px;
        --mdc-icon-size: 16px;
      }
      .copy-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .copy-row input {
        flex: 1 1 12rem;
        width: auto;
        min-width: 0;
        font-family: var(--code-font-family, monospace);
      }
      .copy-status:empty {
        display: none;
      }
      .copy-status {
        flex-basis: 100%;
      }
      .switch-row {
        margin-top: 12px;
      }
      .origins > summary {
        cursor: pointer;
      }
      .origins > .hint {
        margin-bottom: 8px;
      }
      .origin-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .origin-list .origin-list {
        margin-top: 6px;
      }
      .origin {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
        font-size: 0.875rem;
      }
      .origin .row-actions {
        margin-top: 6px;
      }
      .origin-line {
        overflow-wrap: anywhere;
      }
      .origin-items {
        margin: 2px 0 0;
        padding-inline-start: 18px;
        overflow-wrap: anywhere;
      }
      span.origin-items {
        display: flex;
        flex-direction: column;
        padding-inline-start: 0;
      }
      .fold-toggle {
        display: inline-flex;
        align-items: center;
        gap: 2px;
        padding-inline-start: 0;
        text-align: start;
        --mdc-icon-size: 18px;
      }
      .split-list {
        display: flex;
        flex-direction: column;
        gap: 6px;
      }
      .split-row {
        align-items: flex-start;
        padding: 8px 10px;
        border: 1px solid var(--divider-color, #e0e0e0);
        border-radius: 8px;
      }
      .split-row input {
        flex: none;
        width: 18px;
        height: 18px;
        margin: 1px 0 0;
      }
      .origin-body {
        display: flex;
        flex-direction: column;
        gap: 2px;
        min-width: 0;
        font-size: 0.875rem;
      }
      .timeline {
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .timeline li {
        position: relative;
        padding: 0 0 12px 22px;
      }
      .timeline li::before {
        content: "";
        position: absolute;
        inset-inline-start: 5px;
        top: 14px;
        bottom: 0;
        border-inline-start: 2px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .timeline li:last-child::before {
        display: none;
      }
      .timeline .dot {
        position: absolute;
        inset-inline-start: 0;
        top: 4px;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        background: var(--dot-color);
      }
      .timeline .entry-title {
        font-weight: 500;
      }
      .timeline .entry-meta {
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
      }
      fieldset {
        margin: 0;
        padding: 0;
        border: none;
      }
      legend {
        margin-bottom: 8px;
        padding: 0;
      }
    `];_request=0;_checkRun=0;_loadedKey="";_rowsCache=null;constructor(){super(),this.snapshot=null,this.locale=Ke(void 0),this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._mode="view",this._copyState="idle",this._dateForm=Hs,this._formError=null,this._numberForm="",this._numberError=null,this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._splitSelection=[],this._pendingPrivate=null,this._pendingReminder=null,this._checking=!1,this._checkStatus=null,this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null}async open(e,r=null,n={}){this._parcelId=e,this._details=null,this._loadError=null,this._mode=n.mode==="number"&&this._parcel?.restricted!==!0?"number":"view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins(),this._load(),await this.showDialog(r),this.isOpen&&this._mode==="number"&&this.focusInDialog("[data-first]")}_switchTo(e){this._busy||e===this._parcelId||(this._parcelId=e,this._details=null,this._loadError=null,this._error=null,this._mode="view",this._copyState="idle",this._formError=null,this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkStatus=null,this._resetOrigins(),this._load(),this.focusAfterRender("[data-current-package]"))}_resetNumber(){this._numberForm="",this._numberError=null}_resetOrigins(){this._originsOpen=!1,this._openFolds=new Set,this._originNotice=null,this._settledMerge=null}dialogClosed(){this._request+=1,this._parcelId=null,this._details=null,this._loading=!1,this._loadError=null,this._mode="view",this._resetNumber(),this._pendingPrivate=null,this._pendingReminder=null,this._checkRun+=1,this._checking=!1,this._checkStatus=null,this._resetOrigins()}canLightDismiss(){return this._mode==="view"&&!this._busy}willUpdate(e){if(super.willUpdate(e),!e.has("snapshot")||!this.isOpen||!this.snapshot)return;this._pendingPrivate=null,this._pendingReminder=null;let r=this.snapshot.parcels.find(n=>n.id===this._parcelId);r&&JSON.stringify(r)!==this._loadedKey&&this._load()}get _parcel(){let e=this._parcelId;return e===null?null:this.snapshot?this.snapshot.parcels.find(r=>r.id===e)??null:this._details?.parcel??null}async _load(){let e=this.hass,r=this._parcelId;if(!e||r===null)return;let n=++this._request,s=this.snapshot?.parcels.find(o=>o.id===r);this._loadedKey=s?JSON.stringify(s):"",this._loading=!0,this._loadError=null;try{let o=await B(e,"get",{parcel_id:r});if(n!==this._request)return;let a=Ls(o);if(!a)throw new Error(i.unknownError);this._details=a}catch(o){n===this._request&&(this._loadError=J(o))}finally{n===this._request&&(this._loading=!1)}}renderContent(){let e=this._parcel;return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?S(e):i.details}
          </h2>
          ${e?this._renderBadges(e):c}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">${this._renderBody(e)}</div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      ${this._mode==="view"?this._renderStatus():c}
      ${e&&!e.restricted?this._renderActions(e):c}
    `}_renderStatus(){let e=this._originNotice,r=this._busy?"true":"false";return l`<div class="dialog-status" role="status">
      ${e?l`<div class="alert" data-origin-notice>
            <ha-icon icon="mdi:email-check-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.text}</span>
            ${e.show?l`<button
                  type="button"
                  class="btn"
                  aria-label=${i.showOtherParcelLabel}
                  aria-disabled=${r}
                  @click=${()=>this._showParcel(e.show)}
                >
                  ${i.showOtherParcel}
                </button>`:c}
            ${e.undo?l`<button type="button" class="btn" aria-disabled=${r} @click=${e.undo}>
                  ${i.undo}
                </button>`:c}
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissOriginNotice}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
      ${this._checkStatus?l`<div class="alert">
            <ha-icon icon="mdi:email-sync-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._checkStatus}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissCheckStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}_renderBadges(e){let r=e.ai?i.aiBadgeLabel:i.aiFilledLabel;return l`<div class="dialog-badges">
      <span class="badge" style=${Y({"--badge-color":dt(e.status)})}>
        ${G(e.status)}
      </span>
      ${(e.ai||e.ai_filled)&&!e.restricted?l`<span class="badge ai" title=${r}>
            ${i.aiBadge}<span class="sr-only">, ${r}</span>
          </span>`:c}
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:c}
      ${e.provisional?l`<span class="badge info">${i.provisional}</span>`:c}
      ${this._returnsOf(e).length?l`<span class="badge return">
            <ha-icon icon=${Ye} aria-hidden="true"></ha-icon>${i.returnBadge}
          </span>`:c}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:c}
    </div>`}_returnsOf(e){return e.restricted?[]:us(this.snapshot?.returns??[],e.id)}_renderBody(e){if(!e)return this.snapshot||!this._loading&&!this._loadError?l`<p class="empty">${i.notFound}</p>`:this._renderLoadState();switch(this._mode){case"date":return this._renderDateForm();case"number":return this._renderNumberForm();case"merge":return this._renderMerge(e);case"split":return this._renderSplit();case"archive":return l`<p>${i.archiveQuestion}</p>`;default:return this._renderView(e)}}_renderLoadState(){return this._loadError?l`<div class="alert error" role="alert">
        <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
        <span class="grow">${p(i.detailsError,{message:this._loadError})}</span>
        <button type="button" class="btn" @click=${this._load}>${i.retry}</button>
      </div>`:l`<p class="empty" role="status">${i.loadingDetails}</p>`}_renderView(e){let r=e.restricted;return l`
      ${!r&&(e.ai||e.ai_filled)?l`<div class="alert">
            <ha-icon icon="mdi:robot-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${e.ai?i.aiNotice:i.aiFilledNotice}</span>
            <button
              type="button"
              class="btn"
              aria-label=${e.ai?i.confirmLabel:i.confirmFilledLabel}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._confirm}
            >
              ${i.confirm}
            </button>
          </div>`:c}
      ${!r&&e.auto_merged?this._renderMergeNotice(e):c}
      ${!r&&e.inferred?this._renderInferredNotice(e):c}
      ${!r&&e.delivered_by_hand?this._renderHandNotice(e):c}
      ${!r&&e.awaiting_number?this._renderAwaitingNotice(e):c}
      ${!r&&e.attention.length?this._renderAttentionNotice(e):c}
      ${!r&&e.provisional?l`<p class="hint">${i.provisionalHint}</p>`:c}
      ${r?c:this._renderPossible(e)}
      ${this._renderFacts(e)}
      ${r?c:l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              .checked=${O(this._pendingPrivate??e.private)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._togglePrivate}
            />
            <span>${i.fieldPrivate}</span>
          </label>`}
      ${!r&&e.return_window?l`<label class="check-row switch-row">
            <input
              type="checkbox"
              role="switch"
              data-return-reminder
              .checked=${O(this._pendingReminder??e.return_reminder)}
              aria-disabled=${this._busy?"true":"false"}
              @click=${this._onPrivateClick}
              @change=${this._toggleReminder}
            />
            <span
              >${e.return_window.report?i.fieldReportReminder:i.fieldReturnReminder}</span
            >
          </label>`:c}
      ${r?c:this._renderOrigins()}
      <h3 class="section-title">${i.timeline}</h3>
      ${this._details?this._renderTimeline(this._details.timeline):this._renderLoadState()}
    `}get _rows(){let e=this._details;if(!e)return[];let r=this._rowsCache;if(r?.details===e&&r.locale===this.locale)return r.rows;let n=Is(e.origins,this.locale);return this._rowsCache={details:e,locale:this.locale,rows:n},n}get _splitRows(){return this._rows.filter(e=>!e.edits)}get _splitChosen(){let e=new Set(this._splitRows.map(r=>r.lead));return this._splitSelection.filter(r=>e.has(r))}_renderOrigins(){let e=this._rows;if(!e.length)return c;let r=this._splitRows.length>=2;return l`<details class="origins" .open=${this._originsOpen} @toggle=${this._onOriginsToggle}>
      <summary class="section-title" data-origins-summary>${Ns(e)}</summary>
      <p class="hint">${i.originsHint}</p>
      <ol class="origin-list">
        ${Os(e).map(n=>this._renderOriginEntry(n,r))}
      </ol>
    </details>`}_renderOriginEntry(e,r){if(e.type==="row")return l`<li class="origin" data-origin=${e.row.lead}>
        ${this._renderOriginBody(e.row,!1)}${this._renderRowActions(e.row,r)}
      </li>`;let n=this._openFolds.has(e.key),s=e.latest.said;return l`<li class="origin fold">
      <span class="origin-line">
        <button
          type="button"
          class="link-btn fold-toggle"
          aria-expanded=${n?"true":"false"}
          @click=${()=>this._toggleFold(e.key)}
        >
          <ha-icon icon=${n?"mdi:chevron-up":"mdi:chevron-down"} aria-hidden="true"></ha-icon>
          ${p(i.originRepeats,{count:String(e.rows.length),sender:e.header})}
        </button>
        ${s?l`<span class="muted">· ${p(i.originRepeatsLatest,{said:s})}</span>`:c}
      </span>
      ${n?l`<ol class="origin-list">
            ${e.rows.map(o=>l`<li class="origin" data-origin=${o.lead}>
                ${this._renderOriginBody(o,!1)}${this._renderRowActions(o,r)}
              </li>`)}
          </ol>`:c}
    </li>`}_renderOriginBody(e,r){let n=c;e.items.length&&r?n=l`<span class="origin-line origin-items">
        ${e.items.map(o=>l`<span class="origin-item">${o}</span>`)}
      </span>`:e.items.length&&(n=l`<ul class="origin-items" aria-label=${i.originItems}>
        ${e.items.map(o=>l`<li>${o}</li>`)}
      </ul>`);let s=e.ai==="all"?i.originAiAll:i.originAiPart;return l`<span class="origin-line">
        <strong>${e.header}</strong>${e.when?l`<span class="muted"> · ${e.when}</span>`:c}${e.ai?l`<span class="muted"> · ${s}</span>`:c}
      </span>
      ${e.said?l`<span class="origin-line">${e.said}</span>`:c}
      ${e.facts.length?l`<span class="origin-line muted">${e.facts.join(" \xB7 ")}</span>`:c}
      ${n}`}_renderRowActions(e,r){let n=e.email&&this.snapshot?.settings.user_is_admin===!0;if(e.edits||!r&&!n)return c;let s=r?Ds(e.splitBlocked):null,o=this._busy?"true":"false",a=e.when?`${e.header} \xB7 ${e.when}`:e.header,d=c;return s?d=l`<span class="hint">${s}</span>`:r&&(d=l`<button
        type="button"
        class="btn"
        data-move
        aria-label=${p(i.moveToNewParcelLabel,{row:a})}
        aria-disabled=${o}
        @click=${()=>this._moveRow(e)}
      >
        ${i.moveToNewParcel}
      </button>`),l`<span class="row-actions">
      ${d}
      ${n?l`<button
            type="button"
            class="btn"
            data-remove
            aria-label=${p(i.removeFromParcelsLabel,{row:a})}
            aria-disabled=${o}
            @click=${()=>this._removeRow(e)}
          >
            ${i.removeFromParcels}
          </button>`:c}
    </span>`}_renderPossible(e){let r=this.snapshot?.merge_suggestions,n=Hi(e,Or(r,e.id),this._dayContext());if(!n.length)return c;let s=this.locale,o=this._busy?"true":"false",a=S(e);return l`<section class="possible" aria-labelledby="possible-title">
      <h3 class="section-title" id="possible-title">${i.possibleMatches}</h3>
      ${zi(n).map((d,u)=>{let h=`possible-hint-${u}`;return l`<p class="hint" id=${h}>${d.hint}</p>
          <ul class="possible-list" aria-labelledby=${h}>
            ${d.matches.map(g=>{let m=pt(g.parcel,s);return l`<li class="possible-item" data-possible=${g.parcel.id}>
                ${this._renderCandidateLines(g.parcel,e.id)}
                <span class="possible-actions">
                  <button
                    type="button"
                    class="btn"
                    data-accept
                    aria-label=${p(i.mergeSuggestedLabel,{candidate:m,title:a})}
                    aria-describedby=${h}
                    aria-disabled=${o}
                    @click=${()=>this._acceptPossible(g)}
                  >
                    ${i.mergeSuggested}
                  </button>
                  <button
                    type="button"
                    class="btn"
                    data-dismiss
                    aria-label=${p(i.notThisOneLabel,{candidate:m,title:a})}
                    aria-describedby=${h}
                    aria-disabled=${o}
                    @click=${()=>this._dismissPossible(g)}
                  >
                    ${i.notThisOne}
                  </button>
                </span>
              </li>`})}
          </ul>`})}
    </section>`}_renderMergeNotice(e){let r=Ft(e.auto_merged?.reason),n=this._mergeWaits(e)?"true":"false",s=S(e),o=this._details?.parcel.id===e.id&&this._details.merged_items_differ,a=r?p(o?i.mergedNoticeItems:i.mergedNotice,{reason:r}):o?i.mergedNoticeNoReasonItems:i.mergedNoticeNoReason;return l`<div class="alert warning">
      <ha-icon icon="mdi:call-merge" aria-hidden="true"></ha-icon>
      <span class="grow">${a}</span>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.undoMergeLabel,{title:s})}
        aria-disabled=${n}
        @click=${this._undoMerge}
      >
        ${i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.keepMergeLabel,{title:s})}
        aria-disabled=${n}
        @click=${this._keepMerge}
      >
        ${i.keep}
      </button>
    </div>`}_renderInferredNotice(e){let r=this._busy?"true":"false",n=S(e);return l`<div class="alert warning">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${hi(e)}</span>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.undoInferredLabel,{title:n})}
        aria-disabled=${r}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
      <button
        type="button"
        class="btn"
        aria-label=${p(i.keepInferredLabel,{title:n})}
        aria-disabled=${r}
        @click=${this._keepInferred}
      >
        ${i.keep}
      </button>
    </div>`}_renderHandNotice(e){return l`<div class="alert">
      <ha-icon icon="mdi:package-variant-closed-check" aria-hidden="true"></ha-icon>
      <span class="grow">${i.handDeliveredNotice}</span>
      <button
        type="button"
        class="btn"
        data-undo-delivered
        aria-label=${p(i.undoHandDeliveredLabel,{title:S(e)})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${this._undoDelivery}
      >
        ${i.undo}
      </button>
    </div>`}_renderAwaitingNotice(e){let r=S(e),n=he(e.order_link);return l`<div class="alert" data-awaiting-number>
      <ha-icon icon="mdi:barcode-off" aria-hidden="true"></ha-icon>
      <div class="grow">
        <span>${n?i.awaitingNumberNotice:i.awaitingNumberNoLinkNotice}</span>
        <div class="alert-buttons">
          ${n?l`<a
                class="btn"
                href=${n}
                target="_blank"
                rel="noopener noreferrer"
                aria-label=${`${p(i.openOrderPageLabel,{title:r})} ${i.opensInNewTab}`}
              >
                ${i.openOrderPage}<ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
              </a>`:c}
          <button
            type="button"
            class="btn"
            data-mode="number"
            aria-label=${p(i.addTrackingNumberLabel,{title:r})}
            @click=${this._addNumber}
          >
            ${i.addTrackingNumber}
          </button>
        </div>
      </div>
    </div>`}_renderAttentionNotice(e){let r=this.locale;return l`<div class="alert warning" data-attention>
      <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
      <span class="grow">${e.attention.map(n=>gs(n,r)).join(" ")}</span>
    </div>`}_renderFacts(e){let r=this.locale,n=I(e),s=n||e.restricted?null:e.estimate,o=K(e.window_start,e.window_end,r),a=T(e),d=e.restricted?null:he(e.tracking_url),u=e.tracking_number?.trim()??"",h=this._details?.orders??[],g=Si(this.snapshot?.parcels??[],e),m=this._details?.parcel.id===e.id?this._details.parcel:null,f=e.has_code?m?.pickup_code??null:null,_=this._returnsOf(e),b=(X,fo)=>l`<div><dt>${X}</dt><dd>${fo}</dd></div>`,E=yi(e,r),ie=e.restricted?null:e.return_window,C=wi(e,this.snapshot?.settings.today??"",r),ze=ki(e,r),un=mi(e),pn=pi(e);return l`<dl class="facts">
      ${b(i.status,vi(e,r))}
      ${E?b(i.delivered,E):c}
      ${ie?b(ie.report?i.reportBy:i.returnBy,this._returnWindowFact(ie)):c}
      ${C?b(i.nextAttempt,C):c}
      ${n?b(i.expected,`${A(n.start,n.end,r,$e)}${un?` \xB7 ${un}`:""}`):s?b(i.expected,l`${Wt(s,r,$e)}
                <p class="hint" data-estimate-reason>${_s(s,e)}</p>`):c}
      ${o?b(i.timeWindow,o):c}
      ${_.length?b(i.returnBadge,l`<ul>
              ${_.map(X=>this._renderReturnLink(X))}
            </ul>`):c}
      ${a||d||!e.restricted?b(i.carrier,l`${a??(e.restricted?"":i.notKnownYet)}${d?l`<a class="link" href=${d} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
      ${u?l`<div>
            <dt><label for="tracking-number">${i.trackingNumber}</label></dt>
            <dd class="copy-row">
              <input id="tracking-number" readonly .value=${u} spellcheck="false" />
              <button
                type="button"
                class="btn"
                aria-label=${i.copyTrackingNumber}
                @click=${this._copy}
              >
                <ha-icon icon="mdi:content-copy" aria-hidden="true"></ha-icon>${i.copy}
              </button>
              <span class="copy-status hint" role="status">
                ${this._copyState==="copied"?i.copied:this._copyState==="failed"?i.copyFailed:""}
              </span>
            </dd>
          </div>`:c}
      ${g.length?b(i.packagesInShipment,l`<ul class="packages">
              ${g.map(X=>this._renderPackage(X,e.id))}
            </ul>`):c}
      ${e.merchant?b(i.merchant,e.merchant):c}
      ${e.seller?b(i.seller,e.seller):c}
      ${pn?b(i.parcelAppName,pn):c}
      ${h.length?b(i.orders,l`<ul>
              ${h.map(X=>l`<li>
                    ${X.number}${X.placed_at?` \xB7 ${F(X.placed_at,r)}`:""}
                  </li>`)}
            </ul>`):e.order_numbers.length?b(i.orders,e.order_numbers.join(", ")):c}
      ${e.references.length?b(i.references,e.references.join(", ")):c}
      ${e.items.length?b(i.items,l`<ul>
              ${e.items.map(X=>l`<li>${X}</li>`)}
            </ul>`):c}
      ${e.pickup_point?b(i.pickupPoint,e.pickup_point):c}
      ${ze?b(i.collectBy,ze):c}
      ${f?b(i.pickupCode,f):c}
      ${e.restricted?c:b(i.parcelId,e.id)}
    </dl>`}_renderReturnLink(e){let r=this.snapshot?.settings.today??"",n=`${mt(e,r)} \xB7 ${x(e.day,this.locale)}`;return e.restricted?l`<li>${n}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openReturn(e.id)}
      >
        ${n}
      </button>
    </li>`}_openReturn(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(Qn,{detail:e})))}_renderPackage(e,r){let n=this.locale,s=e.tracking_number?.trim()||S(e),o=I(e),a=e.delivered_undated?e.delivered_timeless&&V(e.delivered_at,n,we)||i.dateNotKnownInline:e.delivered_at?F(e.delivered_at,n):o?A(o.start,o.end,n):"",d=[G(e.status),a].filter(Boolean).join(" \xB7 ");return e.id===r?l`<li aria-current="true" tabindex="-1" data-current-package>
        <strong>${s}</strong>${d?` \xB7 ${d}`:""}
      </li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-label=${p(i.showPackage,{name:s})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._switchTo(e.id)}
      >
        ${s}</button
      >${d?` \xB7 ${d}`:""}
    </li>`}_renderTimeline(e){if(!e.length)return l`<p class="muted">${i.noTimeline}</p>`;let r=this.locale;return l`<ol class="timeline">
      ${_l(e).map(n=>{let s=G(n.status),o=n.label.trim(),d=[n.undated?n.timeless&&V(n.time,r,we)||i.dateNotKnown:F(n.time,r),De(n.source)].filter(Boolean).join(" \xB7 ");return l`<li style=${Y({"--dot-color":dt(n.status)})}>
          <span class="dot" aria-hidden="true"></span>
          <div class="entry-title">${s}</div>
          ${o&&o!==s?l`<div>${o}</div>`:c}
          ${d?l`<div class="entry-meta">${d}</div>`:c}
        </li>`})}
    </ol>`}_renderDateForm(){let e=this._dateForm,r=this._formError,n=(s,o,a,d=!1)=>{let u=r?.field===s;return l`<label class="field">
        <span class="field-label">${o}</span>
        <input
          type=${a}
          name=${s}
          .value=${O(e[s])}
          ?data-first=${d}
          aria-invalid=${u?"true":"false"}
          aria-describedby=${u?"date-error":c}
          @input=${this._onDateInput}
        />
      </label>`};return l`<form id="date-form" novalidate @submit=${this._saveDate}>
      <div class="form-grid">
        ${n("eta_start",i.fieldEtaStart,"date",!0)}
        ${n("eta_end",i.fieldEtaEnd,"date")}
        ${n("window_start",i.fieldWindowStart,"time")}
        ${n("window_end",i.fieldWindowEnd,"time")}
      </div>
      ${r?l`<div class="alert error" id="date-error" role="alert">
            <span class="grow">${r.message}</span>
          </div>`:c}
    </form>`}_renderNumberForm(){let e=this._numberError;return l`<form id="number-form" novalidate @submit=${this._saveNumber}>
      <label class="field">
        <span class="field-label">${i.fieldTrackingNumber}</span>
        <input
          name="tracking_number"
          required
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          data-first
          .value=${O(this._numberForm)}
          aria-invalid=${e?"true":"false"}
          aria-describedby=${e?"number-error number-hint":"number-hint"}
          @input=${this._onNumberInput}
        />
      </label>
      <p class="hint" id="number-hint">${i.addTrackingNumberHint}</p>
      ${e?l`<div class="alert error" id="number-error" role="alert">
            <span class="grow">${e}</span>
          </div>`:c}
    </form>`}_renderMerge(e){let{pool:r,shown:n,target:s}=this._mergeChoice(e),o=r.likely.length+r.older.length;if(!o)return l`<p class="empty">${i.noMergeCandidates}</p>`;let a=this._mergeQuery.trim()!=="",d=o>gl,u=this._mergeOlder&&!a?r.likely.length:-1,h=!a&&!this._mergeOlder&&r.older.length>0,g=ut(e,this.locale);return l`<p id="merge-intro">${i.mergeIntro}</p>
      ${g?l`<p class="hint" id="merge-evidence" data-amazon-tracking>${g}</p>`:c}
      ${d?l`<label class="field">
            <span class="field-label">${i.mergeSearch}</span>
            <input
              type="search"
              data-first
              autocomplete="off"
              placeholder=${i.mergeSearchPlaceholder}
              .value=${O(this._mergeQuery)}
              @input=${this._onMergeQuery}
            />
          </label>`:c}
      <fieldset class="merge-list" aria-describedby=${g?"merge-intro merge-evidence":"merge-intro"}>
        <legend class="sr-only">${i.mergeChoose}</legend>
        ${n.map((m,f)=>this._renderCandidate(m,e.id,{checked:m.id===s,first:!d&&f===0,olderFirst:f===u}))}
        ${a&&!n.length?l`<p class="empty">${i.mergeNoMatch}</p>`:c}
      </fieldset>
      ${h?l`<button
            type="button"
            class="link-btn"
            ?data-first=${!d&&!n.length}
            @click=${this._showOlderMerge}
          >
            ${p(i.mergeShowOlder,{count:String(r.older.length)})}
          </button>`:c}
      ${this._mergeHint&&!s?l`<p class="hint merge-hint" role="alert">${i.mergeChooseFirst}</p>`:c}`}_renderCandidate(e,r,n){return l`<label class="merge-option">
      <input
        type="radio"
        name="merge-target"
        value=${e.id}
        .checked=${O(n.checked)}
        ?data-first=${n.first}
        ?data-older-first=${n.olderFirst}
        @change=${this._onMergeTarget}
      />
      ${this._renderCandidateLines(e,r)}
    </label>`}_renderCandidateLines(e,r){let n=Ve(e,this.locale),s=n.items?null:ns(Ui(this.snapshot?.merge_suggestions,e.id,r)),o=ut(e,this.locale),a=Mi(e.id,this._ruledOut(r),this._pointsElsewhere(r));return l`<span class="merge-lines">
      <span class="merge-line"><strong>${n.title}</strong> · ${n.when}</span>
      ${a==="ruled_out"?l`<span class="merge-line ruled-out" data-ruled-out>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonRulesOut}</span>
          </span>`:c}
      ${a==="elsewhere"?l`<span class="merge-line ruled-out" data-points-elsewhere>
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span>${i.amazonPointsElsewhere}</span>
          </span>`:c}
      <span class="merge-line muted">${n.carrier}</span>
      ${o?l`<span class="merge-line muted" data-amazon-tracking>${o}</span>`:c}
      ${n.emails?l`<span class="merge-line muted">${n.emails}</span>`:c}
      <span class="merge-line items ${n.items?"":"muted"}">
        ${n.items??n.noItems}
      </span>
      ${s?l`<span class="merge-line items" data-also>${s}</span>`:c}
    </span>`}_dayContext(){let e=this.snapshot?.settings;return{today:e?.today??"",timeZone:e?.time_zone??Intl.DateTimeFormat().resolvedOptions().timeZone}}_renderSplit(){return l`<fieldset aria-describedby="split-hint">
        <legend>${i.splitIntro}</legend>
        <div class="split-list">
          ${this._splitRows.map((e,r)=>l`<label class="check-row split-row">
              <input
                type="checkbox"
                .value=${e.lead}
                .checked=${O(this._splitSelection.includes(e.lead))}
                ?data-first=${r===0}
                @change=${this._onSplitChange}
              />
              <span class="origin-body">${this._renderOriginBody(e,!0)}</span>
            </label>`)}
        </div>
      </fieldset>
      <p class="hint" id="split-hint">${i.splitHint}</p>`}_renderActions(e){let r=this._busy?"true":"false",n=l`<button type="button" class="btn" data-cancel @click=${this._backToView}>
      ${i.cancel}
    </button>`;switch(this._mode){case"date":case"number":return l`<div class="dialog-actions">
          ${n}
          <button
            type="submit"
            form=${`${this._mode}-form`}
            class="btn primary"
            aria-disabled=${r}
          >
            ${i.save}
          </button>
        </div>`;case"merge":{let{pool:s,target:o}=this._mergeChoice(e);return l`<div class="dialog-actions">
          ${n}
          ${s.likely.length+s.older.length?l`<button
                type="button"
                class="btn primary"
                aria-disabled=${this._busy||!o?"true":"false"}
                @click=${this._merge}
              >
                ${i.mergeConfirm}
              </button>`:c}
        </div>`}case"split":{let s=Sr(this._splitChosen,this._splitRows.length);return l`<div class="dialog-actions">
          ${n}
          <button
            type="button"
            class="btn primary"
            aria-disabled=${this._busy||!s?"true":"false"}
            @click=${this._split}
          >
            ${i.splitConfirm}
          </button>
        </div>`}case"archive":return l`<div class="dialog-actions">
          ${n}
          <button
            type="button"
            class="btn primary danger"
            aria-disabled=${r}
            @click=${this._archive}
          >
            ${i.archive}
          </button>
        </div>`;default:{let s=this._splitRows.length>=2;return l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
          <button type="button" class="btn" data-mode="date" @click=${this._editDate}>
            ${i.editDate}
          </button>
          ${Rs(e,this.snapshot?.settings.user_is_admin===!0)?l`<button
                type="button"
                class="btn"
                data-check-again
                title=${i.checkAgainHint}
                aria-disabled=${r}
                @click=${this._checkAgain}
              >
                ${this._checking?i.checkingAgain:i.checkAgain}
              </button>`:c}
          <button type="button" class="btn" data-mode="merge" @click=${this._startMerge}>
            ${i.mergeWith}
          </button>
          ${s?l`<button type="button" class="btn" data-mode="split" @click=${this._startSplit}>
                ${i.split}
              </button>`:c}
          ${e.archived?c:l`<button
                type="button"
                class="btn danger"
                data-mode="archive"
                @click=${this._startArchive}
              >
                ${i.archive}
              </button>`}
          ${Fe(e.status)?l`<span class="spacer"></span>
                <button
                  type="button"
                  class="btn"
                  aria-disabled=${r}
                  @click=${this._markDelivered}
                >
                  <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markDelivered}
                </button>`:c}
        </div>`}}}_setMode(e){this._mode=e,this._error=null,this._formError=null,this.focusAfterRender(e==="archive"?"[data-cancel]":"[data-first], [data-cancel]")}_backToView(){let e=this._mode;this._mode="view",this._error=null,this._formError=null,this._resetNumber(),this.focusAfterRender(`[data-mode="${e}"]`)}_editDate(){let e=this._parcel;this._dateForm=e?ri(e):Hs,this._setMode("date")}_addNumber(){this._resetNumber(),this._setMode("number")}_startMerge(){this._mergeTarget="",this._mergeQuery="",this._mergeOlder=!1,this._mergeHint=!1,this._setMode("merge")}_startSplit(){this._splitSelection=[],this._setMode("split")}_startArchive(){this._setMode("archive")}_parcelService(e,r,n,s){let o=this.hass,a=this._parcel;!o||!a||this.runAction(()=>Q(o,e,{parcel_id:a.id,...r}),n,s)}_confirm(){this._parcelService("update",{confirm:!0})}_mergeWaits(e){return this._busy||this._settledMerge!==null&&this._settledMerge===Kr(e)}_undoMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let r=Kr(e);this._originNotice=null,this._parcelService("undo_merge",{},()=>{this._settledMerge=r,this._originNotice={text:i.mergeUndoneNotice,undo:null,show:null}})}_keepMerge(){let e=this._parcel;if(!e||this._mergeWaits(e))return;let r=Kr(e);this._parcelService("update",{confirm_merge:!0},()=>{this._settledMerge=r})}_undoDelivery(){this._parcelService("undo_delivery",{})}_keepInferred(){this._parcelService("update",{confirm_delivery:!0})}_markDelivered(){this._parcelService("mark_delivered",{})}async _checkAgain(){let e=this.hass,r=this._parcel;if(!e||!r||this._busy)return;let n=++this._checkRun,s=Wr(null);this._checkStatus=null,this._checking=!0,await this.runAction(async()=>{let o=await B(e,"parcel/check_again",{parcel_id:r.id});s=Wr(o)},()=>{let o=this.snapshot?.settings;this._checkStatus=Ts(s,{enabled:o?.ai_enabled===!0,mode:o?.ai_mode??"off"})}),n===this._checkRun&&(this._checking=!1)}_dismissCheckStatus(){this._checkStatus=null}_archive(){this._parcelService("archive",{},()=>this.closeDialog())}_onPrivateClick(e){this._busy&&e.preventDefault()}_returnWindowFact(e){let r=this.snapshot?.settings.today??"",n=r?j(r,e.last_day):null,s=n===null?"":n<=0?i.returnLastDay:n===1?i.returnOneDayLeft:p(i.returnDaysLeft,{count:String(n)}),o=e.report?i.reportTypicalHint:i.returnTypicalHint;return l`${x(e.last_day,this.locale,$e)}${s?` \xB7 ${s}`:""}${e.typical?l`<p class="hint" data-return-hint>${o}</p>`:c}`}_toggleReminder(e){let r=e.currentTarget.checked,n=this.hass,s=this._parcel;!n||!s||this._busy||(this._pendingReminder=r,this.runAction(async()=>{try{await Q(n,"update",{parcel_id:s.id,return_reminder:r})}catch(o){throw this._pendingReminder=null,o}}))}_togglePrivate(e){let r=e.currentTarget.checked,n=this.hass,s=this._parcel;!n||!s||this._busy||(this._pendingPrivate=r,this.runAction(async()=>{try{await Q(n,"update",{parcel_id:s.id,private:r})}catch(o){throw this._pendingPrivate=null,o}}))}_onDateInput(e){let r=e.currentTarget,n=r.name;this._dateForm={...this._dateForm,[n]:r.value},this._formError=null}_saveDate(e){e.preventDefault();let r=this._parcel;if(!r||this._busy)return;let n=this._dateForm,s=Ot(n);if(s){this._formError=s,this.focusAfterRender(`[name="${s.field}"]`);return}let o=ni(r.id,n);this._parcelService("update",o,()=>this._backToView())}_onNumberInput(e){let r=e.currentTarget;r.value!==this._numberForm&&(this._numberError=null),this._numberForm=r.value}_saveNumber(e){if(e.preventDefault(),!this._parcel||this._busy)return;let r=this._numberForm.trim(),n=ti(r);if(this._numberError=n,n){this.focusAfterRender('[name="tracking_number"]');return}this._parcelService("update",{tracking_number:r},()=>this._numberSaved(),s=>{this._numberError=s,this.focusAfterRender('[name="tracking_number"]')})}_numberSaved(){this._mode="view",this._resetNumber(),this.focusAfterRender('[data-mode="date"]')}_mergePool(e){let r=this.snapshot;if(!r)return{likely:[],older:[]};let n=new Set([...this._ruledOut(e.id),...this._pointsElsewhere(e.id)]);return Ni(r.parcels,e,this._dayContext(),n)}_ruledOut(e){let r=this._details;return new Set(r?.parcel.id===e?r.contradicted:[])}_pointsElsewhere(e){let r=this._details;return new Set(r?.parcel.id===e?r.elsewhere:[])}_mergeChoice(e){let r=this._mergePool(e),n=this._mergeQuery.trim(),s=r.likely;n?s=Di([...r.likely,...r.older],n):this._mergeOlder&&(s=[...r.likely,...r.older]);let o=s.some(a=>a.id===this._mergeTarget)?this._mergeTarget:"";return{pool:r,shown:s,target:o}}_onMergeTarget(e){this._mergeTarget=e.currentTarget.value,this._mergeHint=!1}_onMergeQuery(e){this._mergeQuery=e.currentTarget.value}_showOlderMerge(){this._mergeOlder=!0,this.focusAfterRender("[data-older-first]")}_acceptPossible(e){let r=this.hass;if(!r)return;let n=null;this.runAction(async()=>{let s=await B(r,"suggestion/accept",{suggestion_id:e.suggestionId,parcel_id:e.candidateId});n=typeof s?.parcel_id=="string"?s.parcel_id:null},()=>{n!==null&&n!==this._parcelId&&(this._parcelId=n,this._details=null,this._loadError=null,this._load()),this.focusAfterRender("[data-autofocus]")})}_dismissPossible(e){let r=this.hass;r&&this.runAction(()=>B(r,"suggestion/dismiss",{suggestion_id:e.suggestionId,parcel_id:e.candidateId}),()=>{this.focusAfterRender("[data-autofocus]")})}_merge(){let e=this.hass,r=this._parcel;if(!e||!r)return;let{target:n}=this._mergeChoice(r);if(!n){this._mergeHint=!0,this.focusAfterRender('input[name="merge-target"]');return}this.runAction(()=>Q(e,"merge",{parcel_ids:[r.id,n]}),()=>this._backToView())}_onSplitChange(e){let r=e.currentTarget,n=this._splitSelection.filter(s=>s!==r.value);this._splitSelection=r.checked?[...n,r.value]:n}_split(){let e=this._splitRows,r=this._splitChosen;Sr(r,e.length)&&this._parcelService("split",{origins:Ms(e,r)},()=>this._backToView())}_onOriginsToggle(e){this._originsOpen=e.currentTarget.open}_toggleFold(e){let r=new Set(this._openFolds);r.delete(e)||r.add(e),this._openFolds=r}_dismissOriginNotice(){this._originNotice=null}_showParcel(e){e!==null&&this._switchTo(e)}async _focusOrigins(){if(await this.updateComplete,!this.isOpen)return;let e=this.renderRoot.querySelector("dialog [data-origins-summary]");e?e.focus():this.focusInDialog("[data-autofocus]")}_moveRow(e){let r=this.hass,n=this._parcel;if(!r||!n||this._busy)return;let s=n.id,o=null;this._originNotice=null,this.runAction(async()=>{o=await Fn(r,"split",{parcel_id:s,origins:e.ids})},()=>{let a=o;this._originNotice={text:i.movedNotice,undo:a===null?null:()=>this._moveBack(s,a),show:a},this._load(),this._focusOrigins()})}_moveBack(e,r){let n=this.hass;!n||this._busy||this.runAction(()=>Q(n,"merge",{parcel_ids:[e,r]}),()=>{this._originNotice={text:i.movedBackNotice,undo:null,show:null},this._load(),this._focusOrigins()})}_removeRow(e){let r=this.hass,n=this._parcel;if(!r||!n||this._busy)return;let s=n.id,o=null,a=!0;this._originNotice=null,this.runAction(async()=>{let d=await B(r,"origin/remove",{parcel_id:s,origin_id:e.lead});o=typeof d?.filtered_id=="string"?d.filtered_id:null,a=typeof d?.parcel_id=="string"},()=>{let d=o;this._originNotice={text:a?i.removedNotice:i.removedGoneNotice,undo:d===null?null:()=>this._restoreRow(d,s),show:null},a&&this._load(),this._focusOrigins()})}_restoreRow(e,r){let n=this.hass;if(!n||this._busy)return;let s=null,o=[];this.runAction(async()=>{let a=await B(n,"review/restore",{filtered_id:e});s=typeof a?.review_id=="string"?a.review_id:null;let d=a?.parcel_ids;o=Array.isArray(d)?d.filter(u=>typeof u=="string"):[]},()=>{let a=this._parcelId===r&&!this.snapshot?.parcels.some(u=>u.id===r),d=Fs({review:s,parcels:o},r,a);d.follow!==null&&(this._parcelId=d.follow,this._details=null,this._loadError=null),this._originNotice={text:fl[d.notice],undo:null,show:d.show},this._load(),this._focusOrigins()})}async _copy(e){let r=e.currentTarget,n=this._parcel?.tracking_number?.trim();if(!n)return;this._copyState="idle";try{if(!navigator.clipboard?.writeText)throw new Error("Clipboard API unavailable");await navigator.clipboard.writeText(n),this._copyState="copied";return}catch{}let s=this.renderRoot.querySelector("#tracking-number");s?.focus(),s?.select();let o=!1;try{o=document.execCommand("copy")}catch{o=!1}this._copyState=o?"copied":"failed",o&&r.focus()}};M("parcels-details-dialog",Gr);var qr=["all","active","recent","attention","completed"],Zt={all:i.filterAll,active:i.filterActive,recent:i.filterRecent,attention:i.filterAttention,completed:i.filterCompleted},Us={recent:i.filterRecentHint,attention:i.filterAttentionHint},Xt="parcels-filter",Jt="parcels-filter-changed";function Vr(t){return typeof t=="string"&&qr.includes(t)}function zs(){try{return globalThis.localStorage??null}catch{return null}}function er(t=zs()){try{let e=t?.getItem(Xt);return Vr(e)?e:"all"}catch{return"all"}}function Bs(t,e=zs(),r=globalThis.window??null){try{e?.setItem(Xt,t)}catch{}r?.dispatchEvent(new CustomEvent(Jt,{detail:t}))}function bl(t,{today:e,timeZone:r}){let n=be(e),s=ee(n,6),o=d=>d!==null&&y(d,n)>=0&&y(d,s)<=0;if(o(L(t.status_time,r))||o(L(t.delivered_at,r))||Te(t,{today:e,timeZone:r})?.kind==="late")return!0;let a=I(t);return a!==null&&y(a.start,s)<=0&&y(a.end,n)>=0}function Ws(t,e,r){switch(e){case"active":return Fe(t.status);case"attention":return Kt(t,r);case"completed":return!Fe(t.status);case"recent":return bl(t,r);default:return!0}}function js(t,e,{today:r}){switch(e){case"active":return!Se(t,r);case"completed":return Se(t,r);case"attention":return!1;case"recent":{let n=be(r);return y(t.day,n)>=0&&y(t.day,ee(n,6))<=0}default:return!0}}var Yr=class extends ae{static properties={snapshot:{attribute:!1},locale:{attribute:!1},_returnId:{state:!0},_mode:{state:!0}};static styles=[D,ye,R`
      .facts {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 12px 0 0;
      }
      .facts > div {
        display: grid;
        grid-template-columns: minmax(6rem, 32%) minmax(0, 1fr);
        gap: 12px;
        align-items: baseline;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .facts .hint {
        margin-top: 2px;
      }
      .link {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-inline-start: 8px;
        --mdc-icon-size: 16px;
      }
      .emails .entry-meta {
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
      }
    `];constructor(){super(),this.snapshot=null,this.locale=Ke(void 0),this._returnId=null,this._mode="view"}async open(e,r=null){this._returnId=e,this._mode="view",await this.showDialog(r)}dialogClosed(){this._returnId=null,this._mode="view"}canLightDismiss(){return this._mode==="view"&&!this._busy}get _return(){let e=this._returnId;return e===null?null:this.snapshot?.returns.find(r=>r.id===e)??null}renderContent(){let e=this._return,r=this.snapshot?.settings.today??"";return l`
      <div class="dialog-header">
        <div class="dialog-heading">
          <h2 id="dialog-title" class="dialog-title">
            ${e?ne(e):i.returnDetails}
          </h2>
          ${e?this._renderBadges(e,r):c}
        </div>
        <button
          type="button"
          class="icon-btn"
          data-autofocus
          aria-label=${i.close}
          title=${i.close}
          @click=${this.closeDialog}
        >
          <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
        </button>
      </div>
      <div class="dialog-content">${this._renderBody(e)}</div>
      ${this._error?l`<div class="dialog-error">
            <div class="alert error" role="alert">
              <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
              <span class="grow">${this._error}</span>
            </div>
          </div>`:c}
      ${e?this._renderActions(e,r):c}
    `}_renderBadges(e,r){return l`<div class="dialog-badges">
      <span class="badge return">
        <ha-icon icon=${Ye} aria-hidden="true"></ha-icon>${mt(e,r)}
      </span>
      ${e.private||e.restricted?l`<span class="badge">
            <ha-icon icon="mdi:lock" aria-hidden="true"></ha-icon>${i.private}
          </span>`:c}
      ${e.archived?l`<span class="badge">${i.archived}</span>`:c}
    </div>`}_renderBody(e){return e?this._mode==="remove"?l`<p>${i.removeReturnQuestion}</p>`:l`<p class="hint">${i.returnHint}</p>
      ${this._renderFacts(e)}`:l`<p class="empty">${i.returnNotFound}</p>`}_renderFacts(e){let r=this.locale,n=(h,g)=>l`<div><dt>${h}</dt><dd>${g}</dd></div>`,s=Ur(e.pickup_rule),o=e.restricted?null:T(e),a=e.restricted?null:he(e.tracking_url),d=e.tracking_number?.trim()??"",u=this._parcels(e);return l`<dl class="facts">
      ${e.pickup?n(i.pickup,l`${x(e.pickup,r)}${s?l`<div class="hint">${s}</div>`:c}`):c}
      ${e.picked_up?n(i.returnPickedUpAt,F(e.picked_up,r)):c}
      ${e.started?n(i.returnStartedDay,F(e.started,r)):c}
      ${o||a?n(i.returnCarrier,l`${o??""}${a?l`<a class="link" href=${a} target="_blank" rel="noopener noreferrer">
                  ${i.trackOnline}<span class="sr-only"> ${i.opensInNewTab}</span>
                  <ha-icon icon="mdi:open-in-new" aria-hidden="true"></ha-icon>
                </a>`:c}`):c}
      ${d?n(i.trackingNumber,d):c}
      ${e.order_numbers.length?n(i.orders,e.order_numbers.join(", ")):c}
      ${e.items.length?n(i.items,l`<ul>
              ${e.items.map(h=>l`<li>${h}</li>`)}
            </ul>`):c}
      ${u.length?n(i.returnSentBackFrom,l`<ul>
              ${u.map(h=>this._renderParcel(h))}
            </ul>`):c}
      ${e.emails.length?n(i.returnEmails,this._renderEmails(e)):c}
      ${e.restricted?c:n(i.returnId,e.id)}
    </dl>`}_parcels(e){let r=this.snapshot?.parcels??[];return e.parcel_ids.flatMap(n=>r.find(s=>s.id===n)??[])}_renderParcel(e){let r=S(e),n=e.delivered_undated?e.delivered_timeless&&V(e.delivered_at,this.locale,we)||i.dateNotKnownInline:e.delivered_at?F(e.delivered_at,this.locale):"",s=[G(e.status),n].filter(Boolean).join(" \xB7 ");return e.restricted?l`<li>${r} · ${s}</li>`:l`<li>
      <button
        type="button"
        class="link-btn"
        aria-haspopup="dialog"
        aria-label=${p(i.showParcel,{name:r})}
        aria-disabled=${this._busy?"true":"false"}
        @click=${()=>this._openParcel(e.id)}
      >
        ${r}</button
      > · ${s}
    </li>`}_renderEmails(e){let r=this.locale;return l`<ul class="emails">
      ${e.emails.map(n=>{let s=n.label.trim(),o=[n.time?F(n.time,r):"",De(n.source)].filter(Boolean).join(" \xB7 ");return l`<li>
          ${s?l`<div>${s}</div>`:c}
          <div class="entry-meta">${o}</div>
        </li>`})}
    </ul>`}_renderActions(e,r){let n=this._busy?"true":"false",s=!e.restricted&&this.snapshot?.settings.user_is_admin===!0;if(this._mode==="remove"&&s)return l`<div class="dialog-actions">
        <button type="button" class="btn" data-cancel @click=${this._backToView}>
          ${i.cancel}
        </button>
        <button
          type="button"
          class="btn primary danger"
          aria-disabled=${n}
          @click=${this._remove}
        >
          ${i.removeReturn}
        </button>
      </div>`;let o=os(e,r),a=as(e,r);return!s&&!o&&!a?c:l`<div class="dialog-actions" role="group" aria-label=${i.actions}>
      ${s?l`<button type="button" class="btn danger" data-mode="remove" @click=${this._startRemove}>
            ${i.removeReturn}
          </button>`:c}
      <span class="spacer"></span>
      ${a?l`<button
            type="button"
            class="btn"
            aria-label=${p(i.undoPickedUpLabel,{title:ne(e)})}
            aria-disabled=${n}
            @click=${()=>this._markPickedUp(!1)}
          >
            ${i.undo}
          </button>`:c}
      ${o?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${n}
            @click=${()=>this._markPickedUp(!0)}
          >
            <ha-icon icon="mdi:check" aria-hidden="true"></ha-icon>${i.markPickedUp}
          </button>`:c}
    </div>`}_markPickedUp(e){let r=this.hass,n=this._return;if(!r||!n)return;let s=e?"mark_return_picked_up":"undo_return_picked_up";this.runAction(()=>Q(r,s,{return_id:n.id}))}_startRemove(){this._mode="remove",this._error=null,this.focusAfterRender("[data-cancel]")}_backToView(){this._mode="view",this._error=null,this.focusAfterRender('[data-mode="remove"]')}_remove(){let e=this.hass,r=this._return;!e||!r||this.runAction(()=>B(e,"return/remove",{return_id:r.id}),()=>this.closeDialog())}_openParcel(e){this._busy||(this.closeDialog(),this.dispatchEvent(new CustomEvent(Yn,{detail:e})))}};M("parcels-return-dialog",Yr);function tr(t,e,r){let n=t.get(e);return n==="pending"||n!==void 0&&n===r}function rr(t,e,r){if(!e.size)return t;let n=t.filter(s=>!tr(e,s.id,r));return n.length===t.length?t:n}function Qr(t,e){let r=new Map(t);for(let n of e)r.set(n,"pending");return r}function Zr(t,e){let r=new Map(t);for(let n of e)r.delete(n);return r}function Xr(t,e,r,n){let s=new Map(t);for(let o of e)r&&n(o)?s.set(o,r):s.delete(o);return s}function Gs(t,e){let r=null;for(let[n,s]of t)s!=="pending"&&s!==e&&(r??=new Map(t),r.delete(n));return r??t}function qs(t,e){if(t<=0)return null;let r=t===1?i.aiQueueOne:p(i.aiQueueMany,{count:t});if(e===null)return r;let n=Math.max(1,Math.round(e/60));return n<120?p(i.aiQueueMinutes,{queue:r,minutes:n}):p(i.aiQueueHours,{queue:r,hours:Math.round(n/60)})}function Xe(t,e,r){return t<=0?null:t===1?e:p(r,{count:t})}function Vs(t){let e=[Xe(t.added,i.trustAddedOne,i.trustAddedMany),Xe(t.rechecking,i.trustRecheckOne,i.trustRecheckMany),Xe(t.kept,i.trustKeptOne,i.trustKeptMany)].filter(r=>r!==null);return e.length?p(i.trustDoneWith,{domain:t.domain,parts:e.join(", ")}):p(i.trustDone,{domain:t.domain})}var Ks=3;function vl(t){return t.length<2?t[0]??"":p(i.listAnd,{list:t.slice(0,-1).join(", "),last:t.at(-1)??""})}function Ys(t){if(t.count<=0)return null;let e=t.count===1?i.unreadOne:p(i.unreadMany,{count:t.count});if(!t.senders.length)return`${e}.`;let r=t.senders.slice(0,Ks),n=t.unnamed===1?i.unreadUnknownOne:i.unreadUnknownMany,s=t.senders.length>Ks?[...r,i.unreadOthers]:t.unnamed>0?[...r,n]:r;return p(i.unreadFrom,{unread:e,senders:vl(s)})}function Qs(t){let e=[Xe(t.read,i.retryReadOne,i.retryReadMany),Xe(t.failed,i.retryFailedOne,i.retryFailedMany),Xe(t.gone,i.retryGoneOne,i.retryGoneMany)].filter(r=>r!==null);return e.length?p(i.retryDoneWith,{parts:e.join(", ")}):i.retryNothing}function Zs(t){let e=[[i.checkHeaders,String(t.headers)]];return t.servers.length&&e.push([i.checkServers,t.servers.map(r=>r||i.checkNoServer).join(", ")]),t.originals>0&&e.push([i.checkOriginals,String(t.originals)]),t.used===null?(e.push([i.checkUsed,i.checkUsedNone]),e):(e.push([i.checkUsed,p(i.checkUsedHeader,{n:t.used+1})],["DKIM",t.dkim||i.checkNoResult],["DMARC",t.dmarc||i.checkNoResult],["SPF",t.spf||i.checkNoResult]),e)}function Xs(t){let e=t.subject.trim();return e||(t.removed?i.removedFromParcel:i.noSubject)}var nr="parcels-show-review";function Js(t=globalThis.window??null){if(!t)return!1;let e=new CustomEvent(nr,{cancelable:!0});return t.dispatchEvent(e),e.defaultPrevented}var ir="parcels-review-done";function eo(t,e=globalThis.window??null){if(!e)return!1;let r=t.parcels.length?[t,{...t,parcels:[]}]:[t];for(let n of r){let s=new CustomEvent(ir,{detail:n,cancelable:!0});if(e.dispatchEvent(s),s.defaultPrevented)return!0}return!1}function to(t){return t.review.length+t.merge_suggestions.length+(t.unread_emails.count>0?1:0)}var yl="parcels/subscribe",ro=[2e3,1e4,3e4,6e4,3e5],sr=new Map,wl=0;function io(t,e){try{t(e)}catch(r){console.error(r)}}function no(t,e){t.state=e;for(let r of[...t.listeners.values()])io(r,e)}function so(t){try{t().catch(()=>{})}catch{}}function ar(t){t.retryTimer!==void 0&&(clearTimeout(t.retryTimer),t.retryTimer=void 0)}function or(t){t.connection.removeEventListener("ready",t.onReady),t.connection.removeEventListener("disconnected",t.onDisconnected)}function kl(t){ar(t);let e=ro[Math.min(t.retries,ro.length-1)]??3e5;t.retries+=1,t.retryTimer=setTimeout(()=>{t.retryTimer=void 0,Jr(t)},e)}function Jr(t){if(t.released||t.unsubscribe||t.pending||t.listeners.size===0)return;ar(t);let e=++t.attempt,r=t.epoch,n=()=>!t.released&&t.attempt===e;t.pending=!0;let s;try{s=t.connection.subscribeMessage(o=>{n()&&(t.retries=0,no(t,{snapshot:Ps(o),error:null}))},{type:yl},{resubscribe:!1})}catch(o){s=Promise.reject(o)}s.then(o=>{if(n()){t.pending=!1,t.unsubscribe=o;return}t.epoch===r&&so(o),t.released&&t.attempt===e+1&&(t.pending=!1,or(t))},o=>{n()?(t.pending=!1,no(t,{snapshot:t.state.snapshot,error:J(o)}),kl(t)):t.released&&t.attempt===e+1&&(t.pending=!1,or(t))})}function $l(t,e){if(!t.listeners.delete(e)||t.listeners.size>0)return;t.released=!0,t.attempt+=1,ar(t),sr.get(t.connection)===t&&sr.delete(t.connection);let r=t.unsubscribe;t.unsubscribe=null,r&&so(r),t.pending||or(t)}function xl(t){let e={connection:t,listeners:new Map,state:{snapshot:null,error:null},epoch:0,attempt:0,unsubscribe:null,pending:!1,released:!1,retries:0,retryTimer:void 0,onReady:()=>{e.released||e.unsubscribe||(e.pending=!1,e.retries=0,Jr(e))},onDisconnected:()=>{e.epoch+=1,e.attempt+=1,e.unsubscribe=null,e.pending=!1,ar(e),e.released&&or(e)}};return e}function oo(t,e){let r=++wl,n=sr.get(t);n?(n.listeners.set(r,e),(n.state.snapshot||n.state.error)&&io(e,n.state)):(n=xl(t),sr.set(t,n),n.listeners.set(r,e),t.addEventListener("ready",n.onReady),t.addEventListener("disconnected",n.onDisconnected),Jr(n));let s=n,o=!0;return()=>{o&&(o=!1,$l(s,r))}}var lr=class{snapshot=null;error=null;_host;_connection=null;_unsubscribe=null;_hostConnected=!1;constructor(e){this._host=e,e.addController(this)}setConnection(e){e!==this._connection&&(this._release(),this._connection=e,this.snapshot=null,this.error=null,this._hostConnected&&this._subscribe(),this._host.requestUpdate())}hostConnected(){this._hostConnected=!0,this._subscribe()}hostDisconnected(){this._hostConnected=!1,this._release()}_subscribe(){!this._connection||this._unsubscribe||(this._unsubscribe=oo(this._connection,e=>{this.snapshot=e.snapshot??this.snapshot,this.error=e.error,this._host.requestUpdate()}))}_release(){let e=this._unsubscribe;this._unsubscribe=null,e?.()}};var gt=class extends se{static properties={_actionError:{state:!0}};_snapshots=new lr(this);_hass=void 0;_hassKey=null;_locale=null;_localeKey="";constructor(){super(),this._actionError=null}get hass(){return this._hass}set hass(e){this._hass=e,this._snapshots.setConnection(e?.connection??null),this.toggleAttribute("dark",e?.themes?.darkMode===!0);let r=JSON.stringify([e?.language,e?.locale?.language,e?.locale?.time_format,e?.locale?.time_zone,e?.config?.time_zone,e?.user?.is_admin,e?.themes?.darkMode]);r!==this._hassKey&&(this._hassKey=r,this.requestUpdate()),this.hassChanged()}hassChanged(){}get snapshot(){return this._snapshots.snapshot}get locale(){let e=this._snapshots.snapshot?.settings.time_zone,r=`${this._hassKey??""}|${e??""}`;return(!this._locale||r!==this._localeKey)&&(this._locale=Ke(this._hass,e),this._localeKey=r),this._locale}async callService(e,r,n){let s=this._hass;if(!s)return!1;this._actionError=null;try{return await Q(s,e,r),!0}catch(o){return this._actionError=p(n,{message:J(o)}),!1}}renderBanners(){let{snapshot:e,error:r}=this._snapshots;return!r&&!this._actionError?c:l`<div class="banners">
      ${r?l`<div class="alert ${e?"warning":"error"}" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              ${p(e?i.refreshError:i.loadError,{message:r})}
            </span>
          </div>`:c}
      ${this._actionError?l`<div class="alert error" role="alert">
            <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
            <span class="grow">${this._actionError}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissActionError}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}renderLoading(){return this._snapshots.error?c:l`<p class="empty" role="status">${i.loading}</p>`}showActionError(e){this._actionError=e}keepFocus(e){this.updateComplete.then(()=>{!this.shadowRoot?.activeElement&&Je()&&e()?.focus()})}_dismissActionError(){this._actionError=null,this.keepFocus(()=>this.messageFocusTarget())}},Ae=class extends gt{static properties={_busyParcels:{state:!0},_filter:{state:!0},_announcement:{state:!0}};_focusedParcel=null;_focusedReturn=null;constructor(){super(),this._busyParcels=new Set,this._filter=er(),this._announcement=""}connectedCallback(){super.connectedCallback(),this._filter=er(),window.addEventListener(Jt,this._onFilterEvent),window.addEventListener("storage",this._onStorage),window.addEventListener("location-changed",this._onLocationChanged),window.addEventListener("popstate",this._onLocationChanged),window.addEventListener(ir,this._onReviewDone)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(Jt,this._onFilterEvent),window.removeEventListener("storage",this._onStorage),window.removeEventListener("location-changed",this._onLocationChanged),window.removeEventListener("popstate",this._onLocationChanged),window.removeEventListener(ir,this._onReviewDone)}setFilter(e){this._filter=e,Bs(e)}filterParcels(e,r){let n=this._filter;if(n==="all")return r;let s={today:e.settings.today,timeZone:e.settings.time_zone};return r.filter(o=>Ws(o,n,s))}filterReturns(e,r){let n=this._filter;if(n==="all")return r;let s={today:e.settings.today};return r.filter(o=>js(o,n,s))}_candidates=null;possiblyFor(e){let r=this.snapshot;if(!r)return null;this._candidates?.snapshot!==r&&(this._candidates={snapshot:r,map:Fi(r.merge_suggestions)});let n=this._candidates.map,s=new Set(e.map(a=>a.id)),o=new Map;for(let a of e)for(let d of n.get(a.id)??[])s.has(d.id)||o.set(d.id,d);return o.size?ts([...o.values()]):null}_onFilterEvent=e=>{let r=e.detail;Vr(r)&&(this._filter=r)};_onStorage=e=>{(e.key===null||e.key===Xt)&&(this._filter=er())};_onLocationChanged=()=>{this._openLinked()};_openLinked(){let e=this.snapshot;if(!e||!this.isConnected)return;let{pathname:r,search:n,hash:s}=window.location,o=xs(n);if(o===n)return;window.history.replaceState(window.history.state,"",`${r}${o}${s}`);let a=$s(n);if(a?.kind==="parcel"){let d=e.parcels.find(u=>u.id===a.id);d&&this.openDetails(d,null)}else if(a?.kind==="return"){let d=e.returns.find(u=>u.id===a.id);d&&this.openReturn(d,null)}}willUpdate(e){super.willUpdate(e);let r=this.shadowRoot?.activeElement,n=r instanceof HTMLElement?r.closest(".chip"):null;this._focusedParcel=n?.dataset.parcelId??null,this._focusedReturn=n?.dataset.returnId??null}updated(e){super.updated(e),this._restoreFocus(),this._openLinked()}_restoreFocus(){let e=this._focusedParcel,r=this._focusedReturn;if(this._focusedParcel=null,this._focusedReturn=null,this.shadowRoot?.activeElement||!Je())return;let n=e!==null?Gt(e):r!==null?Br(r):null;n&&this.renderRoot.querySelector(n)?.focus()}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback], button.chip-main")}messageFocusTarget(){return this.renderRoot.querySelector("h2.title")??this.focusFallback()}_onReviewDone=e=>{let r=e.detail;if(e.defaultPrevented||this.hidden||!this.isConnected||!this.snapshot||!r)return;let n=null;if(r.parcels.length){for(let s of r.parcels)if(n=this.renderRoot.querySelector(Gt(s)),n)break}else n=this.renderRoot.querySelector("h2.title")??this.focusFallback();n&&(n.focus(),this.shadowRoot?.activeElement===n&&(e.preventDefault(),r.message&&this.announce(r.message)))};announce(e){this._announcement="",this.updateComplete.then(()=>{this._announcement=e})}renderAnnouncement(){return l`<div class="sr-only" role="status">${this._announcement}</div>`}openDetails=(e,r,n={})=>{this.renderRoot.querySelector("parcels-details-dialog")?.open(e.id,()=>{(r?.isConnected?r:this.renderRoot.querySelector(Gt(e.id))??this.focusFallback())?.focus()},n)};addNumber=(e,r)=>{this.openDetails(e,r,{mode:"number"})};openReturn=(e,r)=>{this.renderRoot.querySelector("parcels-return-dialog")?.open(e.id,()=>{(r?.isConnected?r:this.renderRoot.querySelector(Br(e.id))??this.focusFallback())?.focus()})};undoMerge=e=>{this._parcelAction(e.id,"undo_merge",{parcel_id:e.id},i.undoFailed)};keepMerge=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_merge:!0},i.keepFailed)};undoInferred=e=>{this._parcelAction(e.id,"undo_delivery",{parcel_id:e.id},i.undoInferredFailed)};keepInferred=e=>{this._parcelAction(e.id,"update",{parcel_id:e.id,confirm_delivery:!0},i.keepInferredFailed)};renderDetailsDialog(){return l`<parcels-details-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-return=${this._onOpenReturn}
    ></parcels-details-dialog>`}renderReturnDialog(){return l`<parcels-return-dialog
      .hass=${this.hass}
      .snapshot=${this.snapshot}
      .locale=${this.locale}
      @parcels-error=${this._onDialogError}
      @parcels-open-parcel=${this._onOpenParcel}
    ></parcels-return-dialog>`}_opener(){let e=this.shadowRoot?.activeElement;return e instanceof HTMLElement?e:this.focusFallback()}_onOpenParcel(e){let r=this.snapshot?.parcels.find(s=>s.id===e.detail),n=this._opener();r&&n&&this.openDetails(r,n)}_onOpenReturn(e){let r=this.snapshot?.returns.find(s=>s.id===e.detail),n=this._opener();r&&n&&this.openReturn(r,n)}async _parcelAction(e,r,n,s){if(!this._busyParcels.has(e)){this._busyParcels=new Set([...this._busyParcels,e]);try{await this.callService(r,n,s)}finally{let o=new Set(this._busyParcels);o.delete(e),this._busyParcels=o}}}_onDialogError(e){this.showActionError(e.detail)}};function Je(){let t=document.activeElement;return!t||t===document.body}function dr(t){if(typeof t!="object"||t===null||Array.isArray(t))throw new Error(i.configInvalid);return t}function cr(t){let e=t.title;if(e!=null){if(typeof e!="string")throw new Error(i.configTitle);return e.trim()}}function ur(t){return typeof t.type=="string"?t.type:""}function en(t){let e=dr(t),r=e.show_archived??!0;if(typeof r!="boolean")throw new Error(i.configShowArchived);return{type:ur(e),title:cr(e),show_archived:r}}function tn(t){let e=dr(t);return{type:ur(e),title:cr(e)}}function rn(t){let e=dr(t);return{type:ur(e),title:cr(e)}}var Sl=/^person\.[a-z0-9_]+$/;function nn(t){let e=dr(t),r=e.person??null;if(r!==null&&(typeof r!="string"||!Sl.test(r)))throw new Error(i.configPerson);let n=e.hide_when_empty??!0;if(typeof n!="boolean")throw new Error(i.configHideWhenEmpty);return{type:ur(e),title:cr(e),person:r,hide_when_empty:n}}function Ce(t,e){return t===void 0?e:t||null}var Rl=600,Tl=616,El={weekday:"short"},Al={day:"numeric"},Cl={weekday:"long",day:"numeric",month:"long"},Pl={weekday:"long",day:"numeric",month:"short"},sn=class extends Ae{static properties={_config:{state:!0},_weekOffset:{state:!0},_narrow:{state:!0},_refreshing:{state:!0}};static styles=[D,je,R`
      .heading {
        flex: 1 1 12rem;
        min-width: 0;
      }
      .range {
        margin: 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .title + .range {
        margin-top: 2px;
      }
      .attention {
        margin: 2px 0 0;
        font-size: 0.875rem;
        color: var(--primary-text-color, #212121);
      }
      .attention .link-btn {
        color: inherit;
      }
      .attention .link-btn:first-child {
        margin-inline-start: -4px;
      }
      .attention .attention-link,
      .day.late-group .day-label {
        /* As the chips' "Late" line: at least 4.5:1, light and dark. */
        color: color-mix(in srgb, var(--error-color, #db4437) 40%, var(--primary-text-color, #212121));
      }
      .controls {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 4px 8px;
      }
      .nav {
        display: flex;
        align-items: center;
        gap: 2px;
      }
      .spin {
        animation: spin 1s linear infinite;
      }
      @keyframes spin {
        to {
          transform: rotate(360deg);
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .spin {
          animation: none;
        }
      }

      .grid {
        display: grid;
        row-gap: 6px;
        padding: 4px 12px 16px;
      }
      .day-bg {
        grid-row: 1 / -1;
        border-inline-start: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .day-bg:first-child {
        border-inline-start-color: transparent;
      }
      .day-bg.today {
        border-radius: 8px;
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-head {
        grid-row: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 2px;
        min-width: 0;
        padding: 6px 0 2px;
        font-size: 0.75rem;
        color: var(--secondary-text-color, #727272);
      }
      .day-head .dow {
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .day-head .dom {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        min-width: 28px;
        height: 28px;
        border-radius: 14px;
        color: var(--primary-text-color, #212121);
        font-size: 0.9375rem;
        font-weight: 500;
      }
      .day-head.today .dow {
        color: var(--primary-color, #03a9f4);
        font-weight: 600;
      }
      .day-head.today .dom {
        background: var(--primary-color, #03a9f4);
        color: var(--text-primary-color, #fff);
      }
      .grid .chip {
        align-self: start;
        margin: 0 3px;
      }
      .grid .chip.cont-before {
        margin-inline-start: 0;
      }
      .grid .chip.cont-after {
        margin-inline-end: 0;
      }
      .week-empty {
        grid-column: 1 / -1;
        grid-row: 2;
        margin: 0;
        padding: 16px 0;
        color: var(--secondary-text-color, #727272);
        text-align: center;
      }
      .week-empty.stacked {
        padding: 8px 16px;
      }
      .later {
        margin: 0;
        padding: 4px 16px 12px;
        font-size: 0.875rem;
      }
      .filters {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        padding: 0 16px 8px;
      }
      .filter-btn {
        min-height: 32px;
        padding: 0 12px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 16px;
        background: transparent;
        color: var(--primary-text-color, #212121);
        font-size: 0.8125rem;
        font-weight: 500;
        cursor: pointer;
      }
      .filter-btn:hover {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .filter-btn[aria-pressed="true"] {
        border-color: transparent;
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 18%, transparent);
        color: var(--primary-color, #03a9f4);
      }

      .days {
        display: flex;
        flex-direction: column;
        gap: 2px;
        margin: 0;
        padding: 4px 12px 16px;
        list-style: none;
      }
      .day {
        display: flex;
        flex-direction: column;
        gap: 6px;
        padding: 8px;
        border-radius: 8px;
      }
      .day.compact {
        flex-direction: row;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 2px 8px;
        padding: 4px 8px;
      }
      .day.today {
        background: color-mix(in srgb, var(--primary-color, #03a9f4) 8%, transparent);
      }
      .day-label {
        display: flex;
        align-items: center;
        gap: 6px;
        margin: 0;
        font-size: 0.875rem;
        font-weight: 500;
      }
      .day.compact .day-label {
        font-weight: 400;
        color: var(--secondary-text-color, #727272);
      }
      .day.compact .muted {
        font-size: 0.8125rem;
      }
      .day.today .day-label {
        color: var(--primary-color, #03a9f4);
      }
      .day-chips {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
    `];_resizeObserver=null;_resizeFrame=0;_layoutCache=null;_attentionCache=null;constructor(){super(),this._config=en({}),this._weekOffset=0,this._narrow=!1,this._refreshing=!1}static getStubConfig(){return{}}setConfig(e){this._config=en(e)}getCardSize(){let e=this._layout();if(!e)return 4;if(this._narrow){let r=e.perDay.reduce((s,o)=>s+o.length,0);return 9+(e.items.some(Re)?1:0)+r}return 3+Math.max(1,e.lanes)}getGridOptions(){return{columns:"full",rows:"auto",min_columns:6}}connectedCallback(){super.connectedCallback(),typeof ResizeObserver<"u"&&(this._resizeObserver??=new ResizeObserver(e=>{let r=e[e.length-1]?.contentRect.width??0;cancelAnimationFrame(this._resizeFrame),this._resizeFrame=requestAnimationFrame(()=>this._measure(r))}),this._resizeObserver.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._resizeObserver?.disconnect(),cancelAnimationFrame(this._resizeFrame)}firstUpdated(e){super.firstUpdated(e),this._measure(this.getBoundingClientRect().width)}focusFallback(){return this.renderRoot.querySelector("[data-focus-fallback]")}_measure(e){e<=0||(e<Rl?this._narrow=!0:e>=Tl&&(this._narrow=!1))}_monday(e){return ee(be(e.settings.today),7*this._weekOffset)}_layout(){let e=this.snapshot;if(!e)return null;let r=this._monday(e),n=this._config.show_archived,s=this._filter,o=this._layoutCache;if(o&&o.snapshot===e&&o.monday===r&&o.showArchived===n&&o.filter===s)return o.layout;let a=ms(this.filterParcels(e,e.parcels),r,{today:e.settings.today,timeZone:e.settings.time_zone},{showArchived:n},this.filterReturns(e,e.returns));return this._layoutCache={snapshot:e,monday:r,showArchived:n,filter:s,layout:a},a}render(){let e=this.snapshot,r=this._layout(),n=Ce(this._config.title,i.defaultWeekTitle),s=r?A(r.start,r.end,this.locale,di):"";return l`<ha-card>
        <div class="header">
          <div class="heading">
            ${n?l`<h2 class="title" tabindex="-1">${n}</h2>`:c}
            ${s?l`<p class="range" aria-live="polite">${s}</p>`:c}
            ${e?this._renderAttention(e):c}
          </div>
          <div class="controls">
            <div class="nav" role="group" aria-label=${i.weekNavigation}>
              <button
                type="button"
                class="icon-btn"
                aria-label=${i.previousWeek}
                title=${i.previousWeek}
                @click=${this._previousWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-left" aria-hidden="true"></ha-icon>
              </button>
              <button type="button" class="btn" title=${i.goToToday} @click=${this._thisWeek}>
                ${i.today}
              </button>
              <button
                type="button"
                class="icon-btn"
                aria-label=${i.nextWeek}
                title=${i.nextWeek}
                @click=${this._nextWeek}
              >
                <ha-icon class="flip" icon="mdi:chevron-right" aria-hidden="true"></ha-icon>
              </button>
            </div>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.refresh}
              title=${i.refresh}
              aria-disabled=${this._refreshing?"true":"false"}
              @click=${this._refresh}
            >
              <ha-icon
                class=${this._refreshing?"spin":""}
                icon="mdi:refresh"
                aria-hidden="true"
              ></ha-icon>
            </button>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.calendarFeed}
              title=${i.calendarFeed}
              aria-haspopup="dialog"
              data-calendar-feed
              @click=${this._openFeed}
            >
              <ha-icon icon="mdi:calendar-export" aria-hidden="true"></ha-icon>
            </button>
            <button type="button" class="btn" data-focus-fallback @click=${this._openAdd}>
              <ha-icon icon="mdi:plus" aria-hidden="true"></ha-icon>${i.addParcel}
            </button>
          </div>
        </div>
        ${this._renderFilters()} ${this.renderBanners()}
        ${e&&r?l`${this._narrow?this._renderStacked(e,r,s):this._renderGrid(e,r,s)}${this._renderLater(e,r)}`:l`<div class="content">${this.renderLoading()}</div>`}
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}
      <parcels-add-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-add-dialog>
      <parcels-feed-dialog
        .hass=${this.hass}
        @parcels-error=${this._onAddError}
      ></parcels-feed-dialog>`}_renderAttention(e){let r=this._attentionCount(e),n=e.settings.user_is_admin?to(e):e.merge_suggestions.length;if(r===0&&n===0)return c;let s=r?l`<button
          type="button"
          class="link-btn attention-link"
          title=${i.attentionLabel}
          @click=${this._showAttention}
        >
          ${r===1?i.attentionOne:p(i.attentionMany,{count:r})}
        </button>`:c,o=n?l`<button
          type="button"
          class="link-btn"
          title=${i.attentionReviewLabel}
          @click=${this._showReview}
        >
          ${n===1?i.attentionReviewOne:p(i.attentionReview,{count:n})}
        </button>`:c,a=r&&n?l`<span aria-hidden="true"> · </span>`:c;return l`<p class="attention">${s}${a}${o}</p>`}_attentionCount(e){let r=this._attentionCache;if(r&&r.snapshot===e)return r.count;let n={today:e.settings.today,timeZone:e.settings.time_zone},s=hs(e.parcels,n);return this._attentionCache={snapshot:e,count:s},s}_showAttention(){this.setFilter("attention"),this._thisWeek(),this._focusAttention()}_focusAttention(){this.updateComplete.then(()=>{let e=this.renderRoot.querySelector(".chip.attention");e?.scrollIntoView?.({block:"nearest"}),e?.querySelector("button.chip-main")?.focus({preventScroll:!0})})}_renderLater(e,r){if(this._filter!=="attention")return c;let n={today:e.settings.today,timeZone:e.settings.time_zone},s=fs(e.parcels,r.end,n);if(!s)return c;let{count:o,first:a}=s,d=j(be(e.settings.today),be(a))/7;return l`<p class="later">
      <button
        type="button"
        class="link-btn"
        title=${i.attentionLaterLabel}
        @click=${()=>this._showWeek(d)}
      >
        ${o===1?i.attentionLaterOne:p(i.attentionLater,{count:o})}
      </button>
    </p>`}_showWeek(e){this._weekOffset=e,this._focusAttention()}_showReview(){Js()||this.showActionError(i.reviewCardMissing)}_renderGrid(e,r,n){let s=this.locale,o=e.settings.today,a=r.items.length===0,u={"grid-template-columns":r.busy.map(h=>h||a?"minmax(0, 1fr)":"minmax(0, 0.6fr)").join(" "),"grid-template-rows":`auto repeat(${Math.max(1,r.lanes)}, auto)`};return l`<div
      class="grid"
      role="group"
      aria-label=${p(i.weekOf,{range:n})}
      style=${Y(u)}
    >
      ${r.days.map((h,g)=>l`<div
            class="day-bg ${h===o?"today":""}"
            style=${Y({"grid-column":String(g+1)})}
            aria-hidden="true"
          ></div>`)}
      ${r.days.map((h,g)=>l`<div
            class="day-head ${h===o?"today":""}"
            style=${Y({"grid-column":String(g+1)})}
            aria-current=${h===o?"date":c}
          >
            <span class="dow" aria-hidden="true">${x(h,s,El)}</span>
            <span class="dom" aria-hidden="true">${x(h,s,Al)}</span>
            <span class="sr-only">${x(h,s,Cl)}</span>
          </div>`)}
      ${a?l`<p class="week-empty">${this._emptyText()}</p>`:c}
      ${z(r.items,jt,h=>this._chip(h,!1,{"grid-column":`${h.startCol+1} / ${h.endCol+2}`,"grid-row":String(h.lane+2)}))}
    </div>`}_renderStacked(e,r,n){let s=this.locale,o=e.settings.today,a=this._filter!=="all"&&r.items.length===0;return l`${a?l`<p class="week-empty stacked">${this._emptyText()}</p>`:c}
      <ol class="days" aria-label=${p(i.weekOf,{range:n})}>
      ${r.days.map((d,u)=>{let h=r.perDay[u]??[],g=h.filter(Re),m=g.length?h.filter(_=>!Re(_)):h,f=d===o;return l`${g.length?this._renderLateGroup(g,u):c}<li
          class="day ${m.length?"":"compact"} ${f?"today":""}"
          aria-current=${f?"date":c}
        >
          <p class="day-label">
            ${x(d,s,Pl)}${f?l`<span class="badge info">${i.todayTag}</span>`:c}
          </p>
          ${m.length?l`<ul class="day-chips">
                ${z(m,jt,_=>l`<li>${this._chip(_,!0,void 0,u)}</li>`)}
              </ul>`:l`<span class="muted">${i.noDeliveriesThisDay}</span>`}
        </li>`})}
    </ol>`}_renderLateGroup(e,r){return l`<li class="day late-group">
      <p class="day-label">${i.lateGroup}</p>
      <ul class="day-chips">
        ${z(e,jt,n=>l`<li>${this._chip(n,!0,void 0,r)}</li>`)}
      </ul>
    </li>`}_chip(e,r,n,s){if(e.type==="return")return qt(e.ret,{locale:this.locale,today:this.snapshot?.settings.today??"",position:n,onOpen:this.openReturn});let o=e.continuesBefore&&(!r||s===e.startCol),a=e.continuesAfter&&(!r||s===e.endCol);return Qe(e.parcel,{locale:this.locale,placement:e.placement,continuesBefore:o,continuesAfter:a,showRange:r,members:e.members,possibly:this.possiblyFor(e.members),busy:e.members.some(d=>this._busyParcels.has(d.id)),position:n,onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}_renderFilters(){return l`<div class="filters" role="group" aria-label=${i.filterLabel}>
      ${qr.map(e=>l`<button
            type="button"
            class="filter-btn"
            aria-pressed=${this._filter===e?"true":"false"}
            title=${Us[e]??c}
            @click=${()=>this.setFilter(e)}
          >
            ${Zt[e]}
          </button>`)}
    </div>`}_emptyText(){return this._filter==="all"?i.noDeliveriesThisWeek:i.filterEmptyWeek}_previousWeek(){this._weekOffset-=1}_nextWeek(){this._weekOffset+=1}_thisWeek(){this._weekOffset=0}async _refresh(){if(!this._refreshing){this._refreshing=!0;try{await this.callService("refresh",{},i.refreshFailed)}finally{this._refreshing=!1}}}_openAdd(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-add-dialog")?.open(()=>{r.isConnected&&r.focus()})}_openFeed(e){let r=e.currentTarget;this.renderRoot.querySelector("parcels-feed-dialog")?.open(()=>{r.isConnected&&r.focus()})}_onAddError(e){this.showActionError(e.detail)}};M("parcels-week-card",sn);ve("parcels-week-card",i.weekCardName,i.weekCardDescription);var on=class extends Ae{static properties={_config:{state:!0}};static styles=[D,je,R`
      .list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .content:focus {
        outline: none;
      }
      .filter-note {
        margin: 0 0 8px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
    `];_listCache=null;constructor(){super(),this._config=tn({})}static getStubConfig(){return{}}setConfig(e){this._config=tn(e)}getCardSize(){let e=this._list()?.boxes;return e?1+Math.max(1,e.length):3}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}focusFallback(){return this.renderRoot.querySelector("button.chip-main")??this.renderRoot.querySelector(".content")}_list(){let e=this.snapshot;if(!e)return null;let r=this._filter,n=this._listCache;if(n?.snapshot===e&&n.filter===r)return n;let s=Li(e.parcels),o=this.filterParcels(e,s);return this._listCache={snapshot:e,filter:r,boxes:Ut(o),hidden:s.length-o.length},this._listCache}render(){let e=this._list(),r=Ce(this._config.title,i.defaultListTitle);return l`<ha-card>
        ${r?l`<div class="header"><h2 class="title" tabindex="-1">${r}</h2></div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderList(e.boxes,e.hidden):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderFilterNote(e){return e===0||this._filter==="all"?c:l`<p class="filter-note">
      ${p(i.filterNote,{filter:Zt[this._filter]})} ·
      <button type="button" class="link-btn" @click=${this._showAll}>${i.filterShowAll}</button>
    </p>`}_showAll=()=>{this.setFilter("all")};_renderList(e,r){if(!e.length)return l`${this._renderFilterNote(r)}
        <p class="empty">${r>0?i.noUndatedMatch:i.noUndatedParcels}</p>`;let n=this.locale;return l`${this._renderFilterNote(r)}
      <ul class="list">
      ${z(e,s=>s.parcel.id,({parcel:s,members:o})=>l`<li>
            ${Qe(s,{locale:n,showStatus:!0,showEstimate:!0,members:o,possibly:this.possiblyFor(o),busy:o.some(a=>this._busyParcels.has(a.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
          </li>`)}
    </ul>`}};M("parcels-list-card",on);ve("parcels-list-card",i.listCardName,i.listCardDescription);function ao(t,e){return e===null||t.length===0||t.includes(e)}function lo(t){return t.window_start??t.window_end??"~"}function Pe(t,e){return t<e?-1:t>e?1:0}function Ll(t,e){return+(e.placement.kind==="late")-+(t.placement.kind==="late")||Pe(lo(t.parcel),lo(e.parcel))||Pe(S(t.parcel).toLowerCase(),S(e.parcel).toLowerCase())||Pe(t.parcel.id,e.parcel.id)}function Il(t,e,r){if(!ce(t)||t.status==="ready_for_pickup")return null;let n=I(t),s=L(t.status_time,r),o=t.status==="attempted"?t.next_attempt:null,a={parcel:t,from:null,windowStart:null,windowEnd:null,attempt:!1,more:0};if(o&&(!n||!s||y(n.end,s)<=0))return y(o,e)>0?{...a,day:o,attempt:!0}:null;if(!n||y(n.end,e)<=0)return null;let d=n.start===n.end;return{...a,day:n.end,from:d?null:n.start,windowStart:d?t.window_start:null,windowEnd:d?t.window_end:null}}function Ol(t,e,r){let n=t.map(a=>Il(a,e,r)).filter(a=>a!==null).sort((a,d)=>y(a.day,d.day)||Pe(a.windowStart??a.windowEnd??"~",d.windowStart??d.windowEnd??"~")||Pe(S(a.parcel).toLowerCase(),S(d.parcel).toLowerCase())||Pe(a.parcel.id,d.parcel.id)),s=n[0];if(!s)return null;let o=new Set(n.filter(a=>a.day===s.day).map(a=>a.parcel.shipment_group??a.parcel.id));return{...s,more:o.size-1}}function co(t,e){return t!==null&&y(t.from,e)<=0&&y(t.to,e)>=0}function uo(t,e){let{today:r,time_zone:n}=t.settings,s={today:r,timeZone:n},o=t.parcels.filter(m=>!m.archived&&ao(m.owners,e)),a=new Map,d=[],u=[];for(let m of o){let f=m.status==="out_for_delivery"&&L(m.status_time,n)===r,_=Te(m,s);f&&!co(_,r)&&(_={kind:"eta",from:r,to:r}),co(_,r)&&(f||_.kind!=="eta"||_.to===r)?(a.set(m.id,_),d.push(m)):u.push(m)}let h=Ut(d).map(m=>({...m,placement:a.get(m.parcel.id)})).sort(Ll),g=t.returns.filter(m=>!m.archived&&m.day===r&&ao(m.owners,e)).sort((m,f)=>Pe(ne(m).toLowerCase(),ne(f).toLowerCase())||Pe(m.id,f.id));return{boxes:h,returns:g,next:Ol(u,r,n)}}function an(t){return t.boxes.length===0&&t.returns.length===0&&t.next===null}function po(t,e){return t===ee(e,1)}var Nl="card-visibility-changed",ln=class extends Ae{static properties={_config:{state:!0},preview:{type:Boolean},editMode:{type:Boolean}};static styles=[D,je,R`
      .list {
        display: flex;
        flex-direction: column;
        gap: 6px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .content:focus {
        outline: none;
      }
      .next {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: 4px;
        margin: 10px 0 0;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
      }
      .list + .next,
      .empty + .next {
        padding-top: 8px;
        border-top: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .next-label {
        font-weight: 500;
        color: var(--primary-text-color, #212121);
      }
      .next-title {
        font-size: inherit;
      }
      .note {
        margin: 8px 0 0;
        font-size: 0.8125rem;
        font-style: italic;
        color: var(--secondary-text-color, #727272);
      }
    `];connectedWhileHidden=!0;_viewCache=null;constructor(){super(),this._config=nn({}),this.preview=!1,this.editMode=!1}static getStubConfig(){return{}}setConfig(e){this._config=nn(e)}getCardSize(){if(this._shouldHide())return 0;let e=this._view();return e?1+Math.max(1,e.boxes.length+e.returns.length)+(e.next?1:0):2}getGridOptions(){return{columns:12,rows:"auto",min_columns:3}}_view(){let e=this.snapshot;if(!e)return null;let r=this._config.person,n=this._viewCache;if(n?.snapshot===e&&n.person===r)return n.view;let s=uo(e,r);return this._viewCache={snapshot:e,person:r,view:s},s}_settingUp(){if(this.preview||this.editMode)return!0;let e=this.parentNode;return(e?.host??e)?.localName!=="hui-card"}_shouldHide(){if(!this._config.hide_when_empty||this._settingUp())return!1;let e=this._view();return e?an(e):this._snapshots.error===null}connectedCallback(){super.connectedCallback(),this.requestUpdate()}updated(e){super.updated(e),this._syncHidden()}_syncHidden(){let e=this._shouldHide();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent(Nl,{bubbles:!0,composed:!0,detail:{value:!e}})))}render(){if(this._shouldHide())return c;let e=this._view(),r=Ce(this._config.title,i.defaultTodayTitle);return l`<ha-card>
        ${r?l`<div class="header">
                <h2 class="title" tabindex="-1">${r}</h2>
              </div>`:c}
        ${this.renderBanners()}
        <div class="content" tabindex="-1">
          ${e?this._renderView(e):this.renderLoading()}
        </div>
        ${this.renderAnnouncement()}
      </ha-card>
      ${this.renderDetailsDialog()} ${this.renderReturnDialog()}`}_renderView(e){let n=this.snapshot.settings.today,s=this.locale,o=e.boxes.length===0&&e.returns.length===0,a=this._settingUp();return l`${o?l`<p class="empty">${i.todayNothing}</p>`:l`<ul class="list">
            ${z(e.boxes,d=>d.parcel.id,({parcel:d,members:u,placement:h})=>l`<li>
                  ${Qe(d,{locale:s,placement:h,showStatus:!0,members:u,possibly:this.possiblyFor(u),busy:u.some(g=>this._busyParcels.has(g.id)),onOpen:this.openDetails,onUndoMerge:this.undoMerge,onKeepMerge:this.keepMerge,onUndoInferred:this.undoInferred,onKeepInferred:this.keepInferred,onAddNumber:this.addNumber})}
                </li>`)}
            ${z(e.returns,d=>d.id,d=>l`<li>${qt(d,{locale:s,today:n,onOpen:this.openReturn})}</li>`)}
          </ul>`}
    ${e.next?this._renderNext(e.next,n):c}
    ${a&&this._config.hide_when_empty&&an(e)?l`<p class="note">${i.todayHiddenNote}</p>`:c}`}_renderNext(e,r){let n=this.locale,s=e.from?A(e.from,e.day,n):po(e.day,r)?i.tomorrow:x(e.day,n),o=K(e.windowStart,e.windowEnd,n);o&&(s=`${s} ${o}`),e.attempt&&(s=`${s} \xB7 ${i.nextAttempt}`);let a=S(e.parcel),d=e.parcel;return l`<p class="next">
      <span class="next-label">${i.todayNext}</span>
      ${d.restricted?l`<span class="next-title">${a}</span>`:l`<button
              type="button"
              class="link-btn next-title"
              aria-haspopup="dialog"
              data-next=${d.id}
              @click=${u=>this.openDetails(d,u.currentTarget)}
            >
              ${a}
            </button>`}
      <span class="next-when">· ${s}</span>
      ${e.more?l`<span class="next-more">${p(i.todayNextMore,{count:e.more})}</span>`:c}
    </p>`}};M("parcels-today-card",ln);ve("parcels-today-card",i.todayCardName,i.todayCardDescription);var fe="unread-emails";function _t(t){return`ignored-sender:${t}`}function pr(t){return t.sender_org||t.sender_domain||t.sender}function Ml(t){let e=t.suggestion;return e?t.fill?!0:e.carrier&&!Object.hasOwn(me,e.carrier)?!1:e.kind==="customer_return"||e.tracking_numbers.length>0||e.order_numbers.length>0||!!e.amazon_shipment_id||!!e.reference:!1}var et=["review","filtered"],Dl=new Set(["not_parcel","unknown"]),Fl={weekday:"short",day:"numeric",month:"short"};function mo(t){return N(t.received??t.created)??-1/0}function ho(t){return[...t].sort((e,r)=>mo(r)-mo(e)||(e.id<r.id?-1:e.id>r.id?1:0))}function Hl(t){return[...t].sort((e,r)=>(r.day??"").localeCompare(e.day??"")||(e.id<r.id?-1:e.id>r.id?1:0))}function dn(t,e){if(!t.has(e))return t;let r=new Map(t);return r.delete(e),r}function Ul(t,e){let r=typeof t=="object"&&t!==null?t.parcel_id:void 0;return typeof r=="string"?[r]:e}var cn=class extends gt{static properties={_config:{state:!0},_tab:{state:!0},_editing:{state:!0},_editForm:{state:!0},_editProblem:{state:!0},_busyItems:{state:!0},_itemErrors:{state:!0},_hidden:{state:!0},_confirmClearAll:{state:!0},_confirmTrust:{state:!0},_confirmIgnore:{state:!0},_status:{state:!0},_handingOff:{state:!0},_staying:{state:!0}};static styles=[D,R`
      .tabs {
        display: flex;
        gap: 4px;
        padding: 0 12px;
        border-bottom: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
      }
      .tab {
        min-height: 44px;
        padding: 0 12px;
        border: none;
        border-bottom: 2px solid transparent;
        background: none;
        color: var(--secondary-text-color, #727272);
        font-size: 0.875rem;
        font-weight: 500;
        cursor: pointer;
      }
      .tab:hover {
        color: var(--primary-text-color, #212121);
      }
      .tab[aria-selected="true"] {
        border-bottom-color: var(--primary-color, #03a9f4);
        color: var(--primary-color, #03a9f4);
      }
      .panel {
        padding: 12px 16px 16px;
      }
      .panel:focus-visible {
        outline-offset: -2px;
      }
      .items {
        display: flex;
        flex-direction: column;
        gap: 12px;
      }
      .item {
        padding: 12px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 12px;
      }
      .item:focus-visible {
        outline-offset: 0;
      }
      .item-head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 6px;
        font-size: 0.875rem;
        color: var(--secondary-text-color, #727272);
        overflow-wrap: anywhere;
      }
      .sender {
        font-weight: 500;
        color: var(--primary-text-color, #212121);
      }
      .subject {
        margin: 4px 0 0;
        font-size: 1rem;
        font-weight: 500;
        line-height: 1.35;
        overflow-wrap: anywhere;
      }
      .meta {
        margin: 4px 0 0;
        font-size: 0.8125rem;
        color: var(--secondary-text-color, #727272);
        overflow-wrap: anywhere;
      }
      .block {
        display: block;
      }
      .section-label {
        margin: 12px 0 4px;
        font-size: 0.8125rem;
        font-weight: 600;
        color: var(--secondary-text-color, #727272);
      }
      .facts {
        display: grid;
        grid-template-columns: minmax(6rem, max-content) minmax(0, 1fr);
        gap: 4px 12px;
        margin: 0;
        font-size: 0.875rem;
      }
      .facts dt {
        color: var(--secondary-text-color, #727272);
      }
      .facts dd {
        margin: 0;
        overflow-wrap: anywhere;
      }
      .facts ul {
        margin: 0;
        padding-inline-start: 18px;
      }
      .edit-form {
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-top: 12px;
      }
      .edit-form .alert {
        margin: 0;
      }
      .filtered-hint,
      .queue-hint {
        margin-bottom: 12px;
      }
      .clear-all {
        margin: 0 0 12px;
      }
      .confirm {
        margin-bottom: 12px;
        padding: 12px;
        border: 1px solid var(--divider-color, rgba(0, 0, 0, 0.12));
        border-radius: 12px;
      }
      .confirm p {
        margin: 0;
      }
      .item .confirm {
        margin: 12px 0 0;
      }
      .action-status .alert {
        margin: 0 0 12px;
      }
      .checks {
        margin-top: 8px;
        font-size: 0.875rem;
      }
      .checks summary {
        padding: 12px 0;
        cursor: pointer;
        color: var(--secondary-text-color, #727272);
      }
      .checks .codes {
        margin: 0;
        padding-inline-start: 20px;
      }
      .candidates {
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin: 8px 0 0;
        padding: 0;
        list-style: none;
      }
      .candidate {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px;
        border-radius: 8px;
        background: var(--secondary-background-color, rgba(0, 0, 0, 0.04));
        overflow-wrap: anywhere;
      }
      .candidate .grow {
        flex: 1;
        min-width: 0;
      }
      .ignored {
        margin-top: 16px;
      }
      .ignored .hint {
        margin: 0;
      }
      .subject-lines {
        margin: 4px 0 8px;
        font-size: 0.875rem;
      }
      .items-line {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    `];connectedWhileHidden=!0;_focusedItem=null;_listCache=null;_visibleCache=null;_clearingAll=!1;_decision=null;_handOffPending=!1;constructor(){super(),this._config=rn({}),this._tab="review",this._editing=null,this._editForm=xr(null),this._editProblem=null,this._busyItems=new Set,this._itemErrors=new Map,this._hidden=new Map,this._confirmClearAll=!1,this._confirmTrust=null,this._confirmIgnore=null,this._status=null,this._handingOff=!1,this._staying=!1}static getStubConfig(){return{}}setConfig(e){this._config=rn(e)}getCardSize(){if(!this._visible())return 0;let e=this._visibleLists();if(!e)return 3;let r=this._shownTab(),n=r==="review"?e.review.length+e.suggestions.length+(this._unreadEmails()?1:0):e.filtered.length,s=r==="filtered"?this._ignoredSenders().length:0;return 2+2*Math.max(1,n)+(s?2+s:0)}getGridOptions(){return{columns:12,rows:"auto",min_columns:6}}hassChanged(){this._syncVisibility()}connectedCallback(){super.connectedCallback(),window.addEventListener(nr,this._onShowReview)}disconnectedCallback(){super.disconnectedCallback(),window.removeEventListener(nr,this._onShowReview)}_onShowReview=e=>{e.defaultPrevented||!this._visible()||(e.preventDefault(),this._tab="review",this.scrollIntoView?.({block:"start"}),this.updateComplete.then(()=>this.renderRoot.querySelector("#tab-review, #panel-review")?.focus({preventScroll:!0})))};_admin(){let e=this.snapshot;return e?e.settings.user_is_admin:this.hass?.user?.is_admin===!0}_hasContent(){let e=this.snapshot;return this._admin()||e!==null&&(e.merge_suggestions.length>0||this._actionError!==null||this._status!==null)}_visible(){return this._handingOff||this._staying||this._hasContent()}_shownTab(){return this._admin()?this._tab:"review"}_syncVisibility(){let e=!this._visible();this.hidden!==e&&(this.hidden=e,this.dispatchEvent(new CustomEvent("card-visibility-changed",{bubbles:!0,composed:!0,detail:{value:!e}})))}_lists(){let e=this.snapshot;return e?(this._listCache?.snapshot!==e&&(this._listCache={snapshot:e,review:ho(e.review),suggestions:Hl(e.merge_suggestions),filtered:ho(e.filtered)}),this._listCache):null}_visibleLists(){let e=this._lists();if(!e)return null;let r=this._hidden;if(this._visibleCache?.lists!==e||this._visibleCache.hidden!==r){let n=this.snapshot;this._visibleCache={lists:e,hidden:r,visible:{review:rr(e.review,r,n),suggestions:rr(e.suggestions,r,n),filtered:rr(e.filtered,r,n)}}}return this._visibleCache.visible}_unreadEmails(){let e=this.snapshot;return e&&e.unread_emails.count>0&&!tr(this._hidden,fe,e)?e.unread_emails:null}_ignoredSenders(){let e=this.snapshot;if(!e?.ignored_senders.length)return[];let r=this._hidden;return r.size?e.ignored_senders.filter(n=>!tr(r,_t(n.domain),e)):e.ignored_senders}_listed(e){if(e===fe)return(this.snapshot?.unread_emails.count??0)>0;if(this.snapshot?.ignored_senders.some(n=>_t(n.domain)===e))return!0;let r=this._lists();return r?[...r.review,...r.suggestions,...r.filtered].some(n=>n.id===e):!1}willUpdate(e){super.willUpdate(e);let r=this.shadowRoot?.activeElement,n=r instanceof HTMLElement?r.closest("[data-item-id]"):null;if(n){let o=[...this.renderRoot.querySelectorAll("[data-item-id]")].filter(a=>!a.closest("[hidden]"));this._focusedItem={id:n.dataset.itemId??"",index:o.indexOf(n)}}else this._focusedItem=null;this._hidden=Gs(this._hidden,this.snapshot),this._confirmClearAll&&!this._visibleLists()?.filtered.length&&(this._confirmClearAll=!1,r instanceof HTMLElement&&r.closest(".confirm")&&this._focusAfterUpdate("#panel-filtered"));let s=this._lists();if(s){let o=new Set([...s.review,...s.suggestions,...s.filtered].map(a=>a.id));this._listed(fe)&&o.add(fe);for(let a of this.snapshot?.ignored_senders??[])o.add(_t(a.domain));this._editing!==null&&!o.has(this._editing)&&(this._editing=null,this._editProblem=null);for(let a of this._itemErrors.keys())o.has(a)||(this._itemErrors=dn(this._itemErrors,a))}this._staying&&this.snapshot?.merge_suggestions.length&&(this._staying=!1),this._settleDecision(),this._startsHandOff()&&(this._handingOff=!0,this._handOffPending=!0)}updated(e){super.updated(e),this._syncVisibility(),this._handOffPending&&(this._handOffPending=!1,this._handOff());let r=this._focusedItem;if(this._focusedItem=null,!r||this.shadowRoot?.activeElement||!Je())return;let n=this._shownTab(),o=[...this.renderRoot.querySelector(`#panel-${n}`)?.querySelectorAll("[data-item-id]")??[]];(o.find(d=>d.dataset.itemId===r.id)??o[Math.min(Math.max(r.index,0),o.length-1)]??this.renderRoot.querySelector(`#tab-${n}, #panel-${n}`))?.focus()}render(){if(!this._visible())return c;let e=this._visibleLists(),r=Ce(this._config.title,i.defaultReviewTitle);return l`<ha-card>
      ${r?l`<div class="header"><h2 class="title">${r}</h2></div>`:c}
      ${this.renderBanners()}
      ${e?this._renderLists(e):l`<div class="content">${this.renderLoading()}</div>`}
    </ha-card>`}_renderLists(e){let r=this._renderReviewList(e.review,e.suggestions);return this._admin()?l`${this._renderTabs(e.review.length+e.suggestions.length+(this._unreadEmails()?1:0),e.filtered.length)}
      <div
        class="panel"
        role="tabpanel"
        id="panel-review"
        aria-labelledby="tab-review"
        tabindex="0"
        ?hidden=${this._tab!=="review"}
      >
        ${r}
      </div>
      <div
        class="panel"
        role="tabpanel"
        id="panel-filtered"
        aria-labelledby="tab-filtered"
        tabindex="0"
        ?hidden=${this._tab!=="filtered"}
      >
        ${this._renderFilteredList(e.filtered)}
      </div>`:l`<div
        class="panel"
        role="region"
        id="panel-review"
        aria-label=${i.tabReview}
        tabindex="0"
      >
        ${r}
      </div>`}_renderTabs(e,r){let n=s=>p(i.tabCount,{label:s==="review"?i.tabReview:i.tabFiltered,count:s==="review"?e:r});return l`<div
      class="tabs"
      role="tablist"
      aria-label=${i.reviewTabs}
      @keydown=${this._onTabKeyDown}
    >
      ${et.map(s=>{let o=this._tab===s;return l`<button
          type="button"
          class="tab"
          role="tab"
          id="tab-${s}"
          data-tab=${s}
          aria-selected=${o?"true":"false"}
          aria-controls="panel-${s}"
          tabindex=${o?"0":"-1"}
          @click=${this._onTabClick}
        >
          ${n(s)}
        </button>`})}
    </div>`}_renderReviewList(e,r){let n=this.snapshot?.settings,s=n?qs(n.ai_queue,n.ai_queue_seconds):null,o=s?l`<p class="hint queue-hint">${s}</p>`:c,a=this._renderStatus("review"),d=this._unreadEmails();return!e.length&&!r.length&&!d?l`${a}${o}<p class="empty">${i.emptyReview}</p>`:l`${a}${o}<div class="items">
      ${d?this._renderUnreadEmails(d):c}
      ${z(r,u=>u.id,(u,h)=>this._renderMergeSuggestion(u,h))}
      ${z(e,u=>u.id,(u,h)=>this._renderReviewItem(u,h))}
    </div>`}_renderUnreadEmails(e){let r=this._busyItems.has(fe)?"true":"false",n=e.newest?F(e.newest,this.locale):"";return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${fe}
      aria-labelledby="unread-emails-title"
      aria-busy=${r}
    >
      <h3 class="subject" id="unread-emails-title">${Ys(e)}</h3>
      ${n?l`<p class="meta">
            ${p(e.count===1?i.receivedOn:i.unreadNewest,{date:n})}
          </p>`:c}
      <p class="hint">${i.unreadHint}</p>
      ${this._renderError(fe)}
      <div class="row-actions">
        <button
          type="button"
          class="btn primary"
          title=${i.unreadRetryHint}
          aria-disabled=${r}
          @click=${this._retryUnread}
        >
          ${i.retry}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.unreadDismissHint}
          aria-disabled=${r}
          @click=${this._dismissUnread}
        >
          ${i.dismiss}
        </button>
      </div>
    </article>`}_renderMergeSuggestion(e,r){let n=this.locale,o=this._busyItems.has(e.id)?"true":"false",a=`suggestion-subject-${r}`,d=pt(e.parcel,n),u=Ft(e.reason),h=this.snapshot?.settings,g=h?[...e.candidates].sort(Ir(e.parcel,{today:h.today,timeZone:h.time_zone})):e.candidates;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${a}
      aria-busy=${o}
    >
      <div class="item-head">
        <span class="badge warning">${i.possibleDuplicate}</span>
      </div>
      <h3 class="subject" id=${a}>
        ${p(i.suggestionTitle,{parcel:Ve(e.parcel,n).title})}
      </h3>
      <p class="subject-lines">${this._renderLines(e.parcel)}</p>
      ${u?l`<p class="meta">${p(i.reasonIs,{reason:u})}</p>`:c}
      <p class="hint">${i.suggestionHint}</p>
      <ul class="candidates">
        ${g.map(m=>{let f=pt(m,n);return l`<li class="candidate">
            <span class="grow">${this._renderLines(m)}</span>
            <button
              type="button"
              class="btn"
              aria-label=${p(i.mergeSuggestedLabel,{candidate:f,title:d})}
              aria-disabled=${o}
              @click=${()=>this._decide(e,"suggestion/accept",{suggestion_id:e.id,parcel_id:m.id},_=>({parcels:Ul(_,[m.id,e.parcel.id]),message:i.reviewDoneMerged}))}
            >
              ${i.mergeSuggested}
            </button>
          </li>`})}
      </ul>
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-label=${p(i.keepApartLabel,{title:d})}
          aria-disabled=${o}
          @click=${()=>this._decide(e,"suggestion/dismiss",{suggestion_id:e.id},()=>({parcels:[e.parcel.id],message:i.reviewDoneKeptApart}))}
        >
          ${i.keepApart}
        </button>
      </div>
    </article>`}_renderLines(e){let r=Ve(e,this.locale),n=ut(e,this.locale);return l`<span class="block"><strong>${r.title}</strong> · ${r.when}</span>
      <span class="meta block">${r.carrier}</span>
      ${n?l`<span class="meta block">${n}</span>`:c}
      ${r.emails?l`<span class="meta block">${r.emails}</span>`:c}
      <span class="meta block items-line">${r.items??r.noItems}</span>`}_renderStatus(e){let r=this._status?.tab===e?this._status:null;return l`<div class="action-status" role="status">
      ${r?l`<div class="alert">
            <ha-icon icon=${r.icon} aria-hidden="true"></ha-icon>
            <span class="grow">${r.text}</span>
            <button
              type="button"
              class="icon-btn"
              aria-label=${i.dismissMessage}
              title=${i.dismissMessage}
              @click=${this._dismissStatus}
            >
              <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon>
            </button>
          </div>`:c}
    </div>`}_renderFilteredList(e){return l`${this._renderStatus("filtered")}
      <p class="hint filtered-hint">${i.filteredHint}</p>
      ${e.length?l`${this._renderClearAll()}
            <div class="items">
            ${z(e,r=>r.id,(r,n)=>this._renderFilteredItem(r,n))}
          </div>`:l`<p class="empty">${i.emptyFiltered}</p>`}
      ${this._renderIgnoredSenders()}`}_renderIgnoredSenders(){let e=this._ignoredSenders();return e.length?l`<section class="ignored" aria-labelledby="ignored-senders-title">
      <h3 class="section-label" id="ignored-senders-title">${i.ignoredSenders}</h3>
      <p class="hint">${i.ignoredSendersHint}</p>
      <ul class="candidates">
        ${z(e,r=>r.domain,r=>{let n=_t(r.domain),s=this._busyItems.has(n)?"true":"false";return l`<li
              class="ignored-sender"
              tabindex="-1"
              data-item-id=${n}
              aria-busy=${s}
            >
              <div class="candidate">
                <span class="grow">${r.domain}</span>
                <button
                  type="button"
                  class="btn"
                  aria-label=${p(i.stopIgnoringLabel,{domain:r.domain})}
                  aria-disabled=${s}
                  @click=${()=>{this._unignore(r.domain)}}
                >
                  ${i.stopIgnoring}
                </button>
              </div>
              ${this._renderError(n)}
            </li>`})}
      </ul>
    </section>`:c}_renderClearAll(){return this._confirmClearAll?l`<div
      class="confirm"
      role="group"
      aria-labelledby="clear-all-question"
      @keydown=${this._onConfirmKeyDown}
    >
      <p id="clear-all-question">${i.clearAllQuestion}</p>
      <div class="row-actions">
        <button type="button" class="btn danger primary" @click=${this._clearAll}>
          ${i.clearAll}
        </button>
        <button type="button" class="btn" id="clear-all-cancel" @click=${this._cancelClearAll}>
          ${i.cancel}
        </button>
      </div>
    </div>`:l`<div class="row-actions clear-all">
        <button type="button" class="btn" id="clear-all" @click=${this._askClearAll}>
          ${i.clearAll}
        </button>
      </div>`}_renderHead(e,r,n=c){let s=Xs({subject:e.subject,removed:e.removed===!0});return l`<div class="item-head">
        <span class="sender">${e.sender||e.sender_domain}</span>${n}
      </div>
      <h3 class="subject" id=${r}>${s}</h3>`}_renderError(e){let r=this._itemErrors.get(e);return r?l`<div class="alert error" role="alert">
          <ha-icon icon="mdi:alert-circle-outline" aria-hidden="true"></ha-icon>
          <span class="grow">${r}</span>
        </div>`:c}_renderReviewItem(e,r){let n=this.locale,s=this._busyItems.has(e.id),o=this._editing===e.id,a=`review-subject-${r}`,d=e.received??e.created,u=fi(e.reason),h=[d?p(i.receivedOn,{date:F(d,n)}):"",e.mailbox_owner?p(i.mailboxOf,{owner:e.mailbox_owner}):"",u?p(i.reasonIs,{reason:u}):""].filter(Boolean),g=e.source==="ai"?l`<span class="badge ai" title=${i.aiSuggestionLabel}>
            ${i.aiBadge}<span class="sr-only">, ${i.aiSuggestionLabel}</span>
          </span>`:c;return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${a}
      aria-busy=${s?"true":"false"}
    >
      ${this._renderHead(e,a,g)}
      ${h.length?l`<p class="meta">${h.join(" \xB7 ")}</p>`:c}
      ${e.authenticated?c:l`<div class="alert warning">
            <ha-icon icon="mdi:shield-alert-outline" aria-hidden="true"></ha-icon>
            <span class="grow">
              <strong class="block">${i.unverifiedSender}</strong>
              ${e.trusted_sender?p(i.trustedSenderNote,{domain:pr(e)}):i.unverifiedSenderHint}
            </span>
          </div>`}
      ${e.checks?this._renderChecks(e.checks):c}
      ${e.errors.length?this._renderFailedChecks(e.errors):c}
      ${e.notes.length?this._renderNotes(e.notes):c}
      ${o?this._renderEditForm(e,s):this._renderSuggestion(e.suggestion)}
      ${this._renderError(e.id)} ${o?c:this._renderReviewActions(e,s)}
    </article>`}_renderChecks(e){return l`<details class="checks">
      <summary>${i.senderChecks}</summary>
      <dl class="facts">
        ${Zs(e).map(([r,n])=>l`<dt>${r}</dt><dd>${n}</dd>`)}
      </dl>
    </details>`}_renderFailedChecks(e){return l`<details class="checks">
      <summary>${i.failedChecks}</summary>
      <ul class="codes">
        ${e.map(r=>{let n=_i(r);return l`<li><code>${r}</code>${n?`: ${n}`:c}</li>`})}
      </ul>
    </details>`}_renderNotes(e){return l`<details class="checks">
      <summary>${i.aiNotes}</summary>
      <p class="hint">${i.aiNotesHint}</p>
      <ul class="codes">
        ${e.map(r=>{let n=gi(r);return l`<li><code>${r}</code>${n?`: ${n}`:c}</li>`})}
      </ul>
    </details>`}_renderSuggestion(e){if(!e)return l`<p class="hint section-label">${i.noSuggestion}</p>`;let r=this.locale,n=I(e),s=[[i.fieldKind,lt(e.kind)||null],[i.fieldMerchant,e.merchant],[i.fieldCarrier,T({carrier:e.carrier,carrier_name:null})],[i.fieldTrackingNumbers,e.tracking_numbers.join(", ")||null],[i.fieldOrderNumbers,e.order_numbers.join(", ")||null],[i.fieldReference,e.reference],[e.kind==="customer_return"?i.pickup:i.expected,n?A(n.start,n.end,r,Fl):null],[i.timeWindow,K(e.window_start,e.window_end,r)],[i.pickupPoint,e.pickup_point],[i.pickupCode,e.pickup_code],[i.items,e.items.length?l`<ul>
              ${e.items.map(o=>l`<li>${o}</li>`)}
            </ul>`:null]];return l`<p class="section-label">${i.suggestion}</p>
      <dl class="facts">
        ${s.filter(([,o])=>o!==null&&o!=="").map(([o,a])=>l`<dt>${o}</dt><dd>${a}</dd>`)}
      </dl>`}_renderReviewActions(e,r){let n=r?"true":"false",s=pr(e),o=Ml(e),a=e.known_sender?i.dismissKnownHint:e.free_mail?i.dismissFreeMailHint:null,d=`dismiss-hint-${e.id}`;return l`<div class="row-actions">
      ${o?l`<button
            type="button"
            class="btn primary"
            aria-disabled=${n}
            @click=${()=>this._accept(e)}
          >
            ${i.accept}
          </button>`:c}
      <button
        type="button"
        class=${o?"btn":"btn primary"}
        data-edit
        aria-disabled=${n}
        @click=${()=>this._startEdit(e)}
      >
        ${i.edit}
      </button>
      <button
        type="button"
        class="btn"
        aria-describedby=${a?d:c}
        aria-disabled=${n}
        @click=${()=>this._command(e.id,"review/dismiss",{review_id:e.id})}
      >
        ${i.dismiss}
      </button>
      ${e.trusted_sender||e.fill||a?c:l`<button
            type="button"
            class="btn"
            data-trust
            title=${p(i.trustSenderHint,{domain:s})}
            aria-disabled=${n}
            aria-expanded=${e.authenticated?c:this._confirmTrust===e.id?"true":"false"}
            @click=${()=>this._askTrust(e)}
          >
            ${i.trustSender}
          </button>`}
      ${a?c:l`<button
            type="button"
            class="btn danger"
            data-ignore
            title=${p(i.ignoreSenderHint,{domain:s})}
            aria-disabled=${n}
            aria-expanded=${this._confirmIgnore===e.id?"true":"false"}
            @click=${()=>this._askIgnore(e)}
          >
            ${i.ignoreSender}
          </button>`}
    </div>
    ${a?l`<p class="hint" id=${d}>${p(a,{domain:s})}</p>`:c}
    ${this._confirmTrust===e.id?this._renderTrustConfirm(e,s,r):c}
    ${this._confirmIgnore===e.id?this._renderIgnoreConfirm(e,s,r):c}`}_renderIgnoreConfirm(e,r,n){let s=`ignore-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${o=>this._onIgnoreKeyDown(o,e.id)}
    >
      <p id=${s}>${p(i.ignoreQuestion,{domain:r})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${n?"true":"false"}
          @click=${()=>this._ignore(e)}
        >
          ${p(i.ignoreConfirm,{domain:r})}
        </button>
        <button
          type="button"
          class="btn"
          data-ignore-cancel
          @click=${()=>this._cancelIgnore(e.id)}
        >
          ${i.cancel}
        </button>
      </div>
    </div>`}_renderTrustConfirm(e,r,n){let s=`trust-question-${e.id}`;return l`<div
      class="confirm"
      role="group"
      aria-labelledby=${s}
      @keydown=${o=>this._onTrustKeyDown(o,e.id)}
    >
      <p id=${s}>${p(i.trustQuestion,{domain:r})}</p>
      <div class="row-actions">
        <button
          type="button"
          class="btn danger primary"
          aria-disabled=${n?"true":"false"}
          @click=${()=>{this._trust(e)}}
        >
          ${p(i.trustConfirm,{domain:r})}
        </button>
        <button type="button" class="btn" data-trust-cancel @click=${()=>this._cancelTrust(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </div>`}_renderEditForm(e,r){let n=this._editForm,s=this._editProblem,o=Object.keys(Ct).filter(h=>!Dl.has(h)||h===n.kind);o.includes(n.kind)||o.unshift(n.kind);let a=At();n.carrier&&!Object.hasOwn(me,n.carrier)&&a.unshift({id:n.carrier,name:n.carrier});let d=(h,g,m="text")=>{let f=s?.field===h;return l`<label class="field">
        <span class="field-label">${g}</span>
        <input
          type=${m}
          name=${h}
          autocomplete="off"
          .value=${O(n[h])}
          aria-invalid=${f?"true":"false"}
          aria-describedby=${f?"edit-error":c}
          @input=${this._onEditInput}
        />
      </label>`},u=(h,g,m)=>l`<label class="field">
      <span class="field-label">${g}</span>
      <textarea
        name=${h}
        rows="2"
        autocomplete="off"
        spellcheck="false"
        .value=${O(n[h])}
        aria-describedby=${m}
        @input=${this._onEditInput}
      ></textarea>
    </label>`;return l`<form id="edit-form" class="edit-form" novalidate @submit=${this._submitEdit}>
      <div class="form-grid">
        <label class="field">
          <span class="field-label">${i.fieldKind}</span>
          <select name="kind" data-first @change=${this._onEditInput}>
            ${o.map(h=>l`<option value=${h} ?selected=${h===n.kind}>
                  ${lt(h)||h}
                </option>`)}
          </select>
        </label>
        ${d("merchant",i.fieldMerchant)}
        <label class="field">
          <span class="field-label">${i.fieldCarrier}</span>
          <select name="carrier" @change=${this._onEditInput}>
            <option value="" ?selected=${n.carrier===""}>${i.carrierUnknown}</option>
            ${a.map(h=>l`<option value=${h.id} ?selected=${h.id===n.carrier}>
                  ${h.name}
                </option>`)}
          </select>
        </label>
        <div class="field">
          ${u("tracking_numbers",i.fieldTrackingNumbers,"edit-hint-tracking")}
          <p class="hint" id="edit-hint-tracking">${i.hintList}</p>
        </div>
        <div class="field">
          ${u("order_numbers",i.fieldOrderNumbers,"edit-hint-orders")}
          <p class="hint" id="edit-hint-orders">${i.hintList}</p>
        </div>
        ${d("reference",i.fieldReference)}
        ${d("eta_start",i.fieldEtaStart,"date")}
        ${d("eta_end",i.fieldEtaEnd,"date")}
        ${d("window_start",i.fieldWindowStart,"time")}
        ${d("window_end",i.fieldWindowEnd,"time")}
        ${d("pickup_point",i.fieldPickupPoint)}
        ${d("pickup_code",i.fieldPickupCode)}
        <label class="field wide">
          <span class="field-label">${i.fieldItems}</span>
          <textarea
            name="items"
            rows="3"
            .value=${O(n.items)}
            aria-describedby="edit-hint-items"
            @input=${this._onEditInput}
          ></textarea>
          <span class="hint" id="edit-hint-items">${i.hintItems}</span>
        </label>
      </div>
      ${s?l`<div class="alert error" id="edit-error" role="alert">
            <span class="grow">${s.message}</span>
          </div>`:c}
      <div class="row-actions">
        <button type="submit" class="btn primary" aria-disabled=${r?"true":"false"}>
          ${i.acceptWithChanges}
        </button>
        <button type="button" class="btn" @click=${()=>this._cancelEdit(e.id)}>
          ${i.cancel}
        </button>
      </div>
    </form>`}_renderFilteredItem(e,r){let n=`filtered-subject-${r}`,s=e.received??e.created,o=this._busyItems.has(e.id);return l`<article
      class="item"
      tabindex="-1"
      data-item-id=${e.id}
      aria-labelledby=${n}
      aria-busy=${o?"true":"false"}
    >
      ${this._renderHead(e,n)}
      ${s?l`<p class="meta">
            ${p(i.receivedOn,{date:F(s,this.locale)})}
          </p>`:c}
      ${this._renderError(e.id)}
      <div class="row-actions">
        <button
          type="button"
          class="btn"
          aria-disabled=${o?"true":"false"}
          @click=${()=>this._command(e.id,"review/restore",{filtered_id:e.id})}
        >
          ${i.restore}
        </button>
        <button
          type="button"
          class="btn"
          title=${i.clearHint}
          aria-disabled=${o?"true":"false"}
          @click=${()=>this._command(e.id,"filtered/clear",{filtered_id:e.id})}
        >
          ${i.clear}
        </button>
      </div>
    </article>`}_selectTab(e,r){this._tab=e,r&&this.updateComplete.then(()=>this.renderRoot.querySelector(`#tab-${e}`)?.focus())}_onTabClick(e){let r=e.currentTarget.dataset.tab;this._selectTab(r,!1)}_onTabKeyDown(e){let r=et.indexOf(this._tab),n=getComputedStyle(e.currentTarget).direction==="rtl",s;switch(e.key){case"ArrowRight":s=r+(n?-1:1);break;case"ArrowLeft":s=r+(n?1:-1);break;case"Home":s=0;break;case"End":s=et.length-1;break;default:return}e.preventDefault();let o=et[(s+et.length)%et.length];o&&this._selectTab(o,!0)}_focusAfterUpdate(e){this.updateComplete.then(()=>this.renderRoot.querySelector(e)?.focus())}_askClearAll(){this._confirmClearAll=!0,this._focusAfterUpdate("#clear-all-cancel")}_cancelClearAll(){this._confirmClearAll=!1,this._focusAfterUpdate("#clear-all")}_onConfirmKeyDown(e){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelClearAll())}async _clearAll(){let e=this.hass,r=this._visibleLists()?.filtered.map(n=>n.id)??[];if(!(!e||this._clearingAll||!r.length)){this._clearingAll=!0,this._confirmClearAll=!1,this._hidden=Qr(this._hidden,r),this._focusAfterUpdate("#panel-filtered");try{await B(e,"filtered/clear_all"),this._hidden=Xr(this._hidden,r,this.snapshot,n=>this._listed(n))}catch(n){this._hidden=Zr(this._hidden,r),this.showActionError(p(i.actionFailed,{message:J(n)}))}finally{this._clearingAll=!1}}}_focusInItem(e,r){this.updateComplete.then(()=>{let n=this.renderRoot.querySelector(`[data-item-id="${CSS.escape(e)}"]`);(n?.querySelector(r)??n)?.focus()})}_startEdit(e){this._busyItems.has(e.id)||(this._editing=e.id,this._editForm=xr(e.suggestion),this._editProblem=null,this._itemErrors=dn(this._itemErrors,e.id),this._focusInItem(e.id,"[data-first]"))}_cancelEdit(e){this._editing=null,this._editProblem=null,this._focusInItem(e,"[data-edit]")}_onEditInput(e){let r=e.currentTarget,n=r.name;this._editForm={...this._editForm,[n]:r.value},this._editProblem=null}_submitEdit(e){e.preventDefault();let r=this._editing;if(r===null||this._busyItems.has(r))return;let n=Ot(this._editForm);if(n){this._editProblem=n,this._focusInItem(r,`[name="${n.field}"]`);return}this._command(r,"review/accept",{review_id:r,overrides:si(this._editForm)},{onSuccess:()=>{this._editing===r&&(this._editing=null)}})}_accept(e){this._command(e.id,"review/accept",{review_id:e.id})}_askTrust(e){if(!this._busyItems.has(e.id)){if(this._confirmIgnore=null,e.authenticated){this._trust(e);return}this._confirmTrust=e.id,this._focusInItem(e.id,"[data-trust-cancel]")}}_cancelTrust(e){this._confirmTrust=null,this._focusInItem(e,"[data-trust]")}_onTrustKeyDown(e,r){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelTrust(r))}async _trust(e){let r=pr(e);this._confirmTrust=null,this._status=null,this._focusInItem(e.id,"[data-trust]"),await this._command(e.id,"review/trust_sender",{review_id:e.id},{hide:!1,onSuccess:n=>{let s=n??{};this._status={icon:"mdi:shield-check-outline",text:Vs({domain:s.domain??r,added:s.added??0,rechecking:s.rechecking??0,kept:s.kept??0}),tab:"review"}}})}_askIgnore(e){this._busyItems.has(e.id)||(this._confirmTrust=null,this._confirmIgnore=e.id,this._focusInItem(e.id,"[data-ignore-cancel]"))}_cancelIgnore(e){this._confirmIgnore=null,this._focusInItem(e,"[data-ignore]")}_onIgnoreKeyDown(e,r){e.key==="Escape"&&(e.preventDefault(),e.stopPropagation(),this._cancelIgnore(r))}_ignore(e){let r=pr(e);this._confirmIgnore=null,this._status=null,this._command(e.id,"review/ignore_sender",{review_id:e.id},{onSuccess:n=>{let s=n??{};this._status={icon:"mdi:email-off-outline",text:p(i.ignoreDone,{domain:typeof s.domain=="string"&&s.domain?s.domain:r}),tab:"review"}}})}async _unignore(e){let r=_t(e);this._status=null,await this._command(r,"sender/unignore",{domain:e},{onSuccess:n=>{this._status={icon:"mdi:email-check-outline",text:p(i.unignoreDone,{domain:Cs(n).domain||e}),tab:"filtered"}}})}async _retryUnread(){this._status=null,await this._command(fe,"mail/retry_failed",{},{hide:!1,onSuccess:e=>{this._status={icon:"mdi:email-sync-outline",text:Qs(As(e)),tab:"review"}}})}async _dismissUnread(){await this._command(fe,"mail/dismiss_failed",{})}_dismissStatus(){this._status=null,this.keepFocus(()=>this.messageFocusTarget())}messageFocusTarget(){return this.renderRoot.querySelector(`#panel-${this._shownTab()}`)}_decide(e,r,n,s){if(!this.hass||this._busyItems.has(e.id)||this._hidden.has(e.id))return;this._admin()||(this._status=null);let o=null,a=this._command(e.id,r,n,{onSuccess:d=>{o=s(d)}}).then(()=>o);this._decision={suggestionId:e.id,done:a}}_settleDecision(){let e=this._decision;e&&this._hasContent()&&!this.snapshot?.merge_suggestions.some(r=>r.id===e.suggestionId)&&(this._decision=null)}_startsHandOff(){return!this._handingOff&&!this._staying&&!this.hidden&&!this._hasContent()&&!!(this.shadowRoot?.activeElement||this._decision!==null&&Je())}async _handOff(){let e=this._decision,r=e?await e.done:null;if(this._decision===e&&(this._decision=null),await new Promise(s=>setTimeout(s,0)),!this.isConnected||this._hasContent()||!this.shadowRoot?.activeElement&&!Je()){this._handingOff=!1;return}let n=r?.message??i.reviewDoneNothing;eo({parcels:r?.parcels??[],message:n})||(r&&(this._status={icon:"mdi:check",text:r.message,tab:"review"}),this._staying=!0,this.keepFocus(()=>this.messageFocusTarget())),this._handingOff=!1}async _command(e,r,n,{hide:s=!0,onSuccess:o}={}){let a=this.hass;if(!(!a||this._busyItems.has(e)||this._hidden.has(e))){this._busyItems=new Set([...this._busyItems,e]),this._itemErrors=dn(this._itemErrors,e),s&&(this._hidden=Qr(this._hidden,[e]));try{let d=await B(a,r,n);s&&(this._hidden=Xr(this._hidden,[e],this.snapshot,u=>this._listed(u))),o?.(d)}catch(d){this._hidden=Zr(this._hidden,[e]);let u=p(i.actionFailed,{message:J(d)});this._listed(e)?this._itemErrors=new Map([...this._itemErrors,[e,u]]):this.showActionError(u)}finally{let d=new Set(this._busyItems);d.delete(e),this._busyItems=d}}}};M("parcels-review-card",cn);ve("parcels-review-card",i.reviewCardName,i.reviewCardDescription);
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
lit-html/directive.js:
lit-html/directives/repeat.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/directive-helpers.js:
lit-html/directives/live.js:
  (**
   * @license
   * Copyright 2020 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/directives/style-map.js:
lit-html/directives/class-map.js:
  (**
   * @license
   * Copyright 2018 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
