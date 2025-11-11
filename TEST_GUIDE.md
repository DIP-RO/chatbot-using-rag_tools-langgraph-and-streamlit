# Quick Test Guide - RAG Chatbot

## ✅ The Real Problem (NOW FIXED!)

The LLM wasn't being told **WHEN** to use the RAG tool. It's like having a librarian who doesn't know they should search the books!

### What Was Fixed:

1. **Added System Prompt** 📝
   - Explicitly tells the LLM: "When user asks about TechCorp, use search_documents"
   - Before: LLM guessed when to use tools ❌
   - After: LLM follows clear instructions ✅

2. **Better Tool Description** 🔧
   - Listed exactly what questions should trigger RAG
   - Examples of when to use vs when NOT to use

3. **Upgraded Model** 🤖
   - Using GPT-4o-mini (better at tool calling)
   - More reliable tool execution

## 🧪 Test These Questions in Streamlit

### Questions that WILL trigger RAG (✅ Should work now):

1. **"What benefits does TechCorp offer?"**
   - Should show: 🔧 Using `search_documents`
   - Should retrieve: Full benefits list

2. **"Tell me about TechCorp company"**
   - Should show: 🔧 Using `search_documents`
   - Should retrieve: Company info, products, values

3. **"What is TechCorp's contact information?"**
   - Should show: 🔧 Using `search_documents`
   - Should retrieve: Email, phone, address

4. **"What are TechCorp's company values?"**
   - Should show: 🔧 Using `search_documents`
   - Should retrieve: Innovation, Collaboration, etc.

5. **"Does TechCorp offer remote work?"**
   - Should show: 🔧 Using `search_documents`
   - Should retrieve: Yes, from benefits section

### Questions that won't trigger RAG (by design):

- "What's 2 + 2?" → Uses calculator tool
- "What's the weather?" → Uses web search
- "What's AAPL stock price?" → Uses stock tool

## 📊 What You Should See Now

### Before (❌ BROKEN):
```
User: "What benefits does TechCorp offer?"
AI: "I don't have specific information about TechCorp's benefits."
```

### After (✅ FIXED):
```
User: "What benefits does TechCorp offer?"

🔧 Using search_documents...
📄 Found relevant documents
[Expandable section with full document content]

AI: "TechCorp offers the following employee benefits:
- Health insurance (medical, dental, vision)
- 401(k) matching up to 6%
- Unlimited PTO policy
- Remote work options
- Professional development budget of $5,000 per year
- Free gym membership
- Catered lunches on Tuesdays and Thursdays"
```

## 🎯 Expected Behavior

1. **Type question** about TechCorp
2. **See tool indicator**: "🔧 Using `search_documents`..."
3. **Expandable section** appears with retrieved documents
4. **AI response** uses the retrieved information
5. **Response is formatted** with proper line breaks and lists

## 🐛 If It's Still Not Working

### Debug Steps:

1. **Check the status box**
   - Should say "Using `search_documents`"
   - If it doesn't appear, the tool isn't being called

2. **Check terminal output**
   - Look for any errors
   - Verify "✓ RAG Vector store created successfully!"

3. **Try restarting Streamlit**
   ```bash
   pkill -f "streamlit run"
   streamlit run streamlit_with_rag.py
   ```

4. **Test the backend directly**
   ```bash
   python test_rag.py
   ```
   - This bypasses Streamlit to test just the RAG system

5. **Check your .env file**
   - Make sure OPENAI_API_KEY is set
   - The key needs to be valid

## 💡 Pro Tips

1. **Be specific**: "What benefits does TechCorp offer?" is better than "Tell me about benefits"
2. **Use company name**: Mentioning "TechCorp" helps trigger the tool
3. **Check the expander**: Click "View Retrieved Documents" to see what was found
4. **Fresh conversations**: Each new chat starts fresh - tool calling works best with clear questions

## 🎉 Success Indicators

✅ Status box appears with tool name
✅ Expandable "View Retrieved Documents" section
✅ AI response includes specific information from documents
✅ Response is properly formatted with line breaks
✅ Complete information (not truncated)
