package __PACKAGE__

import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import com.useinsider.insider.Insider

// Reference template. If the app already has a FirebaseMessagingService, merge these
// methods into it and keep the existing handling for non-Insider messages.
class InsiderFirebaseMessagingService : FirebaseMessagingService() {
    override fun onMessageReceived(remoteMessage: RemoteMessage) {
        super.onMessageReceived(remoteMessage)
        if (remoteMessage.data["source"] == "Insider") {
            Insider.Instance.handleFCMNotification(applicationContext, remoteMessage)
            return
        }
        // Handle the app's own messages here.
    }

    override fun onNewToken(token: String) {
        super.onNewToken(token)
        Insider.Instance.setPushToken(token)
    }
}
