(function(){
  // Simple chat widget that posts to /api/chat/ with X-API-Key header
  function createWidget(root, apiKey, chatUrl){
    var container = document.createElement('div');
    container.style.border = '1px solid #ddd';
    container.style.padding = '8px';
    container.style.width = '320px';
    container.style.fontFamily = 'Arial, sans-serif';

    var input = document.createElement('textarea');
    input.rows = 3;
    input.style.width = '100%';

    var btn = document.createElement('button');
    btn.innerText = 'Ask';
    btn.style.marginTop = '6px';

    var output = document.createElement('div');
    output.style.marginTop = '8px';

    btn.onclick = function(){
      var question = input.value.trim();
      if(!question) return;
      output.innerText = 'Thinking...';

      fetch(chatUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': apiKey
        },
        body: JSON.stringify({ question: question })
      }).then(function(res){
        return res.json();
      }).then(function(data){
        if(data && data.answer){
          output.innerText = data.answer + '\n\nSources:\n' + (data.results || []).map(function(r){ return r.document_title + ' (chunk ' + r.chunk_index + ')'; }).join('\n');
        } else if(data && data.detail){
          output.innerText = 'Error: ' + data.detail;
        } else {
          output.innerText = 'Unexpected response';
        }
      }).catch(function(err){
        output.innerText = 'Network error';
      });
    };

    container.appendChild(input);
    container.appendChild(btn);
    container.appendChild(output);
    root.appendChild(container);
  }

  var scripts = document.getElementsByTagName('script');
  var my = scripts[scripts.length-1];
  var apiKey = my.getAttribute('data-api-key');
  var chatUrl = my.getAttribute('data-chat-url') || '/api/chat/';
  var root = document.createElement('div');
  document.body.appendChild(root);
  createWidget(root, apiKey, chatUrl);
})();
