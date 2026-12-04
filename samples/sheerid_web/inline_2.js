
                                if (!navigator.globalPrivacyControl) {
                    var newScript = document.createElement("script");
                    newScript.type = "text/javascript";
                    newScript.setAttribute("async", "true");
                    newScript.setAttribute("src", "https://www.googletagmanager.com/gtag/js?id=G-75RKJPZ3NQ");
                    document.documentElement.firstChild.appendChild(newScript);

                    window.dataLayer = window.dataLayer || [];
                    function gtag() { dataLayer.push(arguments); }
                    gtag('js', new Date());
                    gtag('config', 'G-75RKJPZ3NQ');
                }
            