package __PACKAGE__

import android.app.Application
import com.useinsider.insider.Insider

// Reference template. Merge the init line into the app's existing Application class;
// never replace the partner's existing code.
class InsiderApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        // Use lowercase only. The partner name is provided by Insider.
        Insider.Instance.init(this, "__PARTNER_NAME__")
    }
}
