
            import sheerId from "https://cdn.jsdelivr.net/npm/@sheerid/jslib@2.319.0/sheerid.js"

            function getRequest(url, callback) {
                var xhr= new XMLHttpRequest();
                xhr.open('GET', url, false);
                xhr.onload = function() {
                    callback(xhr.response);
                }
                xhr.send();
            }

            var containerId = "my-form";

            // Create a program at my.sheerid.com
            var myProgramId = '67c8c14f5f17a83b745e3f82';
            var baseUrl = 'https://my.sheerid.com';
            var urlParams = new URLSearchParams(window.location.search);

            var verificationLocale = null;
            var verificationId = urlParams.get('verificationId');
            var queryParamLocale = urlParams.get('locale') ? urlParams.get('locale').replace('_','-') : undefined;
            var programConfigurationLocales =  "en-US,ar,bn-IN,bg,zh,zh-HK,hr,cs,da,nl,en-GB,et,fi,fr,fr-CA,de,el,iw,hi-IN,hu,is,id,it,ja,kk,ko,lo,lv,lt,ms,no,pl,pt,pt-BR,ro,ru,sr,sk,sl,es,es-ES,sw,sv,th,tr,uk,ur,vi,zu";
            var activeLocale = queryParamLocale || 'en-US';
            var messagesWithLocale = {};

            if (programConfigurationLocales.length) {
                programConfigurationLocales = programConfigurationLocales.split(',');
                                if (!programConfigurationLocales.includes(queryParamLocale)) queryParamLocale = undefined;
                if (!queryParamLocale) {
                                                            activeLocale = programConfigurationLocales[0];
                }
                programConfigurationLocales.forEach((locale) => {
                    messagesWithLocale[locale] = {};
                });
            }

                                    var pathname = window.location.pathname;
            if (myProgramId.indexOf('templateId') > -1 && pathname && pathname.length > 0) {
                if (!window.location.origin) {
                    window.location.origin = window.location.protocol + "//" + window.location.hostname + (window.location.port ? ':' + window.location.port: '');
                }
                var fallbackTemplateId = pathname.match(/[a-z|\d]{24}/g);
                myProgramId = fallbackTemplateId[0];
                baseUrl = window.location.origin;
            }

            // trigger iframe-1.2.js to fade-in the contents of the modal:
            window.parent.postMessage(JSON.stringify({
                action: "updateHeight",
                height: 650,
            }), "*");

                                    var baseUrlAddSchoolForm = 'https://offers.sheerid.com/sheerid/add-school-request/';
            
            try {
                sheerId.setOptions(    {
    useFingerprinting: true,
    logLevel: 'error',
    restApi: {
        serviceUrl: baseUrl || ''
    },
    urlAddSchoolForm: baseUrlAddSchoolForm,
    locale: verificationLocale || activeLocale,
    messagesWithLocale: messagesWithLocale,
    renderAs: 'landingPage',
    _launchDarklyUserTargeting: true,
    tryAgainAction: { type: 'redirect', target: '_top', url: 'https://one.google.com/ai-student' }
});

                
            } catch (e) {
                console.error('There was an error setting options', e);
            }

            try {
                                } catch (e) {
                console.error('There was an error within custom-scripts', e);
            }

                                                                        
            sheerId.postVerificationSizeUpdates();

            var myDiv = document.getElementById(containerId);
            var myForm = new sheerId.VerificationForm(myDiv, myProgramId);
        