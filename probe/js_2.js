(function() {
	var Embedmap = function(dom, options) {
		if (!dom) {
			return;
		}
		
		this.isReady = false;

		this.options = Object.assign({}, Embedmap.DEFAULTS, options || {});

		this.dom = dom;
        this.dom.style.display = 'flex';
       /* this.dom.style.height = '600px';*/

		var mall = this.options.mall ? this.options.mall :  'dad-da-nang-international-copy-airport-375364464';
		var lang = this.options.lang ? this.options.lang : 'vi';

		this.url = this.options.mainnet
					.replace('%lang', lang)
					.replace('%mall', mall);

		this.iframe = document.createElement('iframe');
		this.iframe.setAttribute('src', this.url);
		this.iframe.setAttribute('frameborder', 0);
		this.iframe.setAttribute('border', 0);
		this.iframe.setAttribute('width', '100%');
		/*this.iframe.setAttribute('height', '600px');*/
		this.iframe.setAttribute('style', 'overflow:hidden; height:100%; width:100%; flex:1;');

		var that = this;
		this.iframe.onload = function() {
			that.isReady = true;
		}

		this.dom.appendChild(this.iframe);
	}

	Embedmap.DEFAULTS = {
		mainnet: 'https://mapscustom.inmapz.com/customers/dad-airport/?lang=%lang',
		lang: 'en',
		mall: null,
	}

	Embedmap.prototype.onReady = function(callback) {
		callback = callback || null;
		
		var that = this;
		var t = setInterval(function() {
			if (that.isReady) {
				clearInterval(t);
				if (typeof callback === 'function') {
					callback.apply(this, null);
				}
			}
		}, 50);
	}

	Embedmap.prototype.changeRef = function(ref_id) {
		ref_id = ref_id || 0;

		if (!ref_id) {
			return;
		}

		var args = [];
		args.push(['ref', ref_id].join('='));

		this.change(args);
	}

	Embedmap.prototype.changeMap = function(data) {
		data = data || {};
		var args = [];
		for(var k in data) {
			args.push([k, data[k]].join('='));
		}

		this.change(args);
	}

	Embedmap.prototype.change = function(args) {
		var hash = (args || []).join('&');
		this.iframe.src = this.url + '#' + hash;
	}

	window.Embedmap = Embedmap;
})();