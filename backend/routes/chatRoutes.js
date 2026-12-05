// Express route definitions for the conversational AI travel assistant under /api/chat.
// Every endpoint in this router requires a valid JWT token so chat history stays private to each user.

import express from 'express';
import {
    handleChatMessage,
    getAllConversations,
    getConversationHistory,
    resetChat
} from '../controllers/chatController.js';
import { protect } from '../middlewares/authMiddleware.js';

// Create an Express router and apply the JWT authentication middleware to all chat endpoints.
const router = express.Router();

router.use(protect);

// POST /api/chat sends a user message to the AI assistant and triggers itinerary generation when all preferences are ready.
router.post('/', handleChatMessage);
// GET /api/chat/sessions returns the list of saved chat sessions belonging to the logged-in user.
router.get('/sessions', getAllConversations);
// GET /api/chat/history/:id loads the full message history, collected preferences, and itinerary for one conversation.
router.get('/history/:id', getConversationHistory);
// POST /api/chat/reset closes active chat collection sessions and starts a fresh conversation screen.
router.post('/reset', resetChat);

export default router;
