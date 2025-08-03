from django import forms
from .models import Product
from django.contrib.auth.forms import AuthenticationForm
from django.forms import ModelForm
from django.forms import inlineformset_factory
from .models import Sale, SaleItem
from .models import Return, SaleItem
from .models import Category
from .models import Customer, Payment


from .models import Supplier
from django import forms

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact', 'producte']


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'contact', 'address', 'credit_limit']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'}),
            'contact': forms.TextInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'}),
            'address': forms.Textarea(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400', 'rows': 3}),
            'credit_limit': forms.NumberInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'}),
        }


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['customer', 'amount', 'payment_type', 'notes']
        widgets = {
            'customer': forms.Select(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'}),
            'amount': forms.NumberInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400', 'step': '0.01'}),
            'payment_type': forms.Select(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'}),
            'notes': forms.Textarea(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Show all customers but order by outstanding balance
        self.fields['customer'].queryset = Customer.objects.all().order_by('-current_balance')
        
        # Customize the choices to show balance info
        choices = []
        for customer in self.fields['customer'].queryset:
            if customer.current_balance > 0:
                label = f"{customer.name} ({customer.contact}) - Outstanding: Rs. {customer.current_balance}"
            else:
                label = f"{customer.name} ({customer.contact}) - Paid Up"
            choices.append((customer.id, label))
        
        self.fields['customer'].choices = [('', 'Select Customer')] + choices


class CreditSaleForm(forms.Form):
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.all(),
        widget=forms.Select(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'}),
        label='Customer'
    )
    paid_amount = forms.DecimalField(
        max_digits=10, 
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400', 'step': '0.01'}),
        label='Amount Paid Now',
        required=False,
        initial=0
    )







class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'


class StockTransactionForm(forms.Form):
    sku = forms.CharField(
        label="Product SKU", 
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'})
    )
    quantity = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'})
    )
    reason = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'w-full p-3 border border-gray-400 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-400'})
    )



class SaleItemForm(ModelForm):
    discount = forms.DecimalField(label='Discount', min_value=0, required=False, initial=0)
    class Meta:
        model = SaleItem
        fields = ['product', 'quantity', 'price_per_item', 'discount']

SaleItemFormSet = inlineformset_factory(
    Sale,
    SaleItem,
    form=SaleItemForm,
    extra=1,
    can_delete=True
)



class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'w-full p-2 border border-gray-300 rounded',
        'placeholder': 'Username'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'w-full p-2 border border-gray-300 rounded',
        'placeholder': 'Password'
    }))



from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'role', 'password1', 'password2')


class ReturnForm(forms.ModelForm):
    class Meta:
        model = Return
        fields = ['sale_item', 'quantity', 'amount', 'reason']
    sale_item = forms.ModelChoiceField(queryset=SaleItem.objects.none(), required=False, label='Sale Item (optional)')

    def __init__(self, *args, **kwargs):
        sale = kwargs.pop('sale', None)
        super().__init__(*args, **kwargs)
        if sale:
            self.fields['sale_item'].queryset = sale.items.all()
        else:
            self.fields['sale_item'].queryset = SaleItem.objects.all()


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
